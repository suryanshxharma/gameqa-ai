# GameQA Godot Telemetry & Automation Bridge
# Attaches to any Godot scene or autoload to provide bi-directional TCP socket control.
# Streams high-frequency telemetry (position, collisions, FPS, memory) to GameQA Python harness
# and executes simulated InputEvents (move_left, move_right, jump, shoot) without native OS keyboard hooks.

extends Node

var server := TCPServer.new()
var client: StreamPeerTCP = null
var port := 48999
var player: CharacterBody2D = null

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	var err := server.listen(port, "127.0.0.1")
	if err == OK:
		print("[GameQA Bridge] Listening for QA Harness on 127.0.0.1:", port)
	else:
		push_error("[GameQA Bridge] Failed to listen on port %d: %d" % [port, err])

func _find_player() -> CharacterBody2D:
	if player and is_instance_valid(player):
		return player
	# Find node named Player or instance of Player
	var tree := get_tree()
	if tree.root:
		var players := tree.get_nodes_in_group("player")
		if players.size() > 0 and players[0] is CharacterBody2D:
			player = players[0]
			return player
		# Fallback recursive search
		player = _search_player_in_node(tree.root)
	return player

func _search_player_in_node(node: Node) -> CharacterBody2D:
	if node is CharacterBody2D and (node.name.to_lower().contains("player") or node.has_method("try_jump")):
		return node
	for child in node.get_children():
		var found = _search_player_in_node(child)
		if found:
			return found
	return null

func _process(_delta: float) -> void:
	if server.is_connection_available():
		client = server.take_connection()
		print("[GameQA Bridge] Connected to GameQA test runner!")

	if client and client.get_status() == StreamPeerTCP.STATUS_CONNECTED:
		# Check incoming commands from Python harness
		while client.get_available_bytes() > 0:
			var line = client.get_utf8_string(client.get_available_bytes())
			for cmd_str in line.split("\n"):
				var trimmed = cmd_str.strip_edges()
				if trimmed.length() > 0:
					_handle_command(trimmed)

func _physics_process(_delta: float) -> void:
	if not client or client.get_status() != StreamPeerTCP.STATUS_CONNECTED:
		return

	var p = _find_player()
	var pos_x = 0.0
	var pos_y = 0.0
	var vel_x = 0.0
	var vel_y = 0.0
	var is_floor = false
	var is_wall = false
	var wall_normal = [0.0, 0.0]

	if p and is_instance_valid(p):
		pos_x = p.global_position.x
		pos_y = p.global_position.y
		vel_x = p.velocity.x
		vel_y = p.velocity.y
		is_floor = p.is_on_floor()
		is_wall = p.is_on_wall()
		if is_wall:
			var norm = p.get_wall_normal()
			wall_normal = [norm.x, norm.y]

	var telemetry = {
		"type": "telemetry",
		"timestamp": Time.get_ticks_msec() / 1000.0,
		"fps": Engine.get_frames_per_second(),
		"pos_x": pos_x,
		"pos_y": pos_y,
		"vel_x": vel_x,
		"vel_y": vel_y,
		"is_on_floor": is_floor,
		"is_on_wall": is_wall,
		"wall_normal": wall_normal,
		"static_memory": OS.get_static_memory_usage()
	}

	var json_str = JSON.stringify(telemetry) + "\n"
	client.put_data(json_str.to_utf8_buffer())

func _handle_command(cmd_str: String) -> void:
	var json = JSON.new()
	var err = json.parse(cmd_str)
	if err != OK:
		return
	var data = json.get_data()
	if not data is Dictionary:
		return

	var cmd_type = data.get("cmd", "")
	if cmd_type == "input":
		# Action input simulation
		var action_name = data.get("action", "")
		var pressed = data.get("pressed", false)
		if action_name != "":
			if pressed:
				Input.action_press(action_name)
			else:
				Input.action_release(action_name)
	elif cmd_type == "teleport":
		var p = _find_player()
		if p:
			var tx = data.get("x", 0.0)
			var ty = data.get("y", 0.0)
			p.global_position = Vector2(tx, ty)
	elif cmd_type == "quit":
		get_tree().quit()

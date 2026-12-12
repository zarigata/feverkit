extends Node
## Debug-only runtime bridge. Requests are private local session files, never a network listener.
var directory: String = ""
var busy: bool = false
var last_frame_ms: float = 0.0

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	directory = OS.get_environment("GAMEFORGE_OBSERVER_DIR") if OS.is_debug_build() and not Engine.is_editor_hint() else ""
	set_process(not directory.is_empty())

func _process(delta: float) -> void:
	last_frame_ms = delta * 1000.0
	if busy:
		return
	var dir = DirAccess.open(directory)
	if dir == null:
		return
	for file in dir.get_files():
		if file.ends_with(".request"):
			busy = true
			await _serve(file)
			busy = false
			break

func _serve(file: String) -> void:
	var path = directory.path_join(file)
	var request = JSON.parse_string(FileAccess.get_file_as_string(path))
	DirAccess.remove_absolute(path)
	var result: Dictionary = {"error":"invalid request"}
	if request is Dictionary:
		result = await _dispatch(str(request.get("op","")), request.get("args",{}))
	var final_path = path.trim_suffix(".request") + ".response"
	var temp_path = final_path + ".tmp"
	var output = FileAccess.open(temp_path,FileAccess.WRITE)
	if output != null:
		output.store_string(JSON.stringify(result))
		output.close()
		DirAccess.rename_absolute(temp_path,final_path)

func _metrics() -> Dictionary:
	return {"fps":Engine.get_frames_per_second(),"frame_ms":last_frame_ms,
		"physics_seconds":Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS),
		"static_memory_bytes":Performance.get_monitor(Performance.MEMORY_STATIC),
		"static_memory_peak_bytes":Performance.get_monitor(Performance.MEMORY_STATIC_MAX),
		"video_memory_bytes":Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED),
		"draw_calls":Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME),
		"primitives":Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME),
		"objects":Performance.get_monitor(Performance.OBJECT_COUNT),
		"nodes":Performance.get_monitor(Performance.OBJECT_NODE_COUNT),
		"orphan_nodes":Performance.get_monitor(Performance.OBJECT_ORPHAN_NODE_COUNT)}

func _v2(v: Vector2) -> Array:
	return [v.x,v.y]
func _v3(v: Vector3) -> Array:
	return [v.x,v.y,v.z]
func _rect(r: Rect2) -> Array:
	return [r.position.x,r.position.y,r.size.x,r.size.y]

func _node_data(node: Node) -> Dictionary:
	var d: Dictionary = {"path":str(node.get_path()),"class":node.get_class(),"name":str(node.name),"scene_file":node.scene_file_path}
	var script = node.get_script()
	if script != null:
		d["script"] = script.resource_path
	if node is CanvasItem:
		d["visible"] = node.is_visible_in_tree()
		d["z_index"] = node.z_index
		d["modulate_alpha"] = node.modulate.a
	if node is Control:
		var t: Transform2D = node.get_global_transform_with_canvas()
		var rect = Rect2(t * Vector2.ZERO,Vector2.ZERO)
		for corner in [Vector2(node.size.x,0),node.size,Vector2(0,node.size.y)]:
			rect = rect.expand(t * corner)
		var clipped = rect
		var ancestor = node.get_parent()
		while ancestor != null:
			if ancestor is Control and ancestor.clip_contents:
				var at: Transform2D = ancestor.get_global_transform_with_canvas()
				var ar = Rect2(at * Vector2.ZERO,Vector2.ZERO)
				for corner in [Vector2(ancestor.size.x,0),ancestor.size,Vector2(0,ancestor.size.y)]:
					ar = ar.expand(at * corner)
				clipped = clipped.intersection(ar)
			ancestor = ancestor.get_parent()
		d["ui_rect"] = _rect(rect)
		d["clipped_rect"] = _rect(clipped)
		d["in_viewport"] = clipped.has_area() and clipped.intersects(node.get_viewport().get_visible_rect())
		d["mouse_filter"] = node.mouse_filter
		d["focus_mode"] = node.focus_mode
		d["has_focus"] = node.has_focus()
		d["clip_contents"] = node.clip_contents
		if node is Label or node is Button or node is LineEdit or node is TextEdit or node is RichTextLabel:
			d["text"] = str(node.text).left(500)
		if node is BaseButton:
			d["disabled"] = node.disabled
			d["pressed"] = node.button_pressed
	if node is Node2D:
		d["position"] = _v2(node.global_position)
		d["screen_position"] = _v2(node.get_global_transform_with_canvas().origin)
	if node is Sprite2D and node.texture != null:
		var local_rect: Rect2 = node.get_rect()
		var transform: Transform2D = node.get_global_transform_with_canvas()
		var bounds = Rect2(transform * local_rect.position, Vector2.ZERO)
		for corner in [Vector2(local_rect.end.x,local_rect.position.y),local_rect.end,Vector2(local_rect.position.x,local_rect.end.y)]:
			bounds = bounds.expand(transform * corner)
		d["sprite_rect"] = _rect(bounds)
	if node is Node3D:
		d["position"] = _v3(node.global_position)
		d["rotation"] = _v3(node.global_rotation)
		d["visible"] = node.is_visible_in_tree()
		var camera = node.get_viewport().get_camera_3d()
		if camera != null:
			d["behind_camera"] = camera.is_position_behind(node.global_position)
			d["camera_distance"] = camera.global_position.distance_to(node.global_position)
			if not d["behind_camera"]:
				d["screen_position"] = _v2(camera.unproject_position(node.global_position))
			if node is MeshInstance3D and node.mesh != null:
				var aabb: AABB = node.get_aabb()
				d["local_aabb"] = {"position":_v3(aabb.position),"size":_v3(aabb.size)}
				var projected = Rect2()
				var count = 0
				for index in range(8):
					var point = node.global_transform * aabb.get_endpoint(index)
					if not camera.is_position_behind(point):
						var screen = camera.unproject_position(point)
						projected = Rect2(screen,Vector2.ZERO) if count == 0 else projected.expand(screen)
						count += 1
				if count > 0:
					d["projected_aabb"] = _rect(projected)
					d["projection_partial"] = count < 8
	if node is CollisionObject2D or node is CollisionObject3D:
		d["collision_layer"] = node.collision_layer
		d["collision_mask"] = node.collision_mask
	if node is CollisionShape2D or node is CollisionShape3D:
		d["disabled"] = node.disabled
	return d

func _snapshot(limit: int) -> Dictionary:
	var queue: Array[Node] = [get_tree().root]
	var nodes: Array = []
	var index = 0
	while index < queue.size() and nodes.size() < limit:
		var node = queue[index]
		index += 1
		if node == self:
			continue
		nodes.append(_node_data(node))
		for child in node.get_children():
			if queue.size() < limit + 1:
				queue.append(child)
	var root = get_tree().root
	var focus = root.gui_get_focus_owner()
	var camera = root.get_camera_3d()
	var hovered = root.call("gui_get_hovered_control") if root.has_method("gui_get_hovered_control") else null
	var current = get_tree().current_scene
	return {"nodes":nodes,"possibly_truncated":nodes.size() >= limit or queue.size() > index,
		"viewport":_rect(root.get_visible_rect()),"focus":str(focus.get_path()) if focus != null else null,
		"hovered_control":str(hovered.get_path()) if hovered != null else null,
		"camera":str(camera.get_path()) if camera != null else null,"scene":current.scene_file_path if current != null else null,
		"metrics":_metrics(),"input_actions":InputMap.get_actions()}

func _dispatch(op: String,args: Dictionary) -> Dictionary:
	match op:
		"metrics":
			return _metrics()
		"snapshot":
			return _snapshot(clampi(int(args.get("limit",200)),1,350))
		"inspect":
			var path = str(args.get("path",""))
			if not path.begins_with("/root"):
				return {"error":"absolute /root node path required"}
			var node = get_node_or_null(NodePath(path))
			return _node_data(node) if node != null else {"error":"node not found"}
		"xray":
			var point = Vector2(float(args.get("x",0)),float(args.get("y",0)))
			var snap = _snapshot(clampi(int(args.get("limit",350)),1,350))
			var candidates: Array = []
			for item in snap.nodes:
				for key in ["ui_rect","sprite_rect","projected_aabb"]:
					if item.has(key):
						var r = item[key]
						if Rect2(r[0],r[1],r[2],r[3]).has_point(point):
							if item.has("clipped_rect"):
								var cr = item["clipped_rect"]
								item["point_in_clipped_rect"] = Rect2(cr[0],cr[1],cr[2],cr[3]).has_point(point)
							candidates.append(item)
							break
			return {"point":_v2(point),"candidates":candidates,"focus":snap.focus,"hovered_control":snap.hovered_control,"possibly_truncated":snap.possibly_truncated,
				"note":"Bounding-box intersections, not exact draw order or pixel occlusion; subviewports and camera clipping can affect coordinates."}
		"screenshot":
			if DisplayServer.get_name() == "headless":
				return {"error":"no rendered viewport in headless mode"}
			await RenderingServer.frame_post_draw
			var image = get_tree().root.get_texture().get_image()
			if image == null or image.is_empty():
				return {"error":"viewport returned no image"}
			var max_width = clampi(int(args.get("max_width",1280)),320,1920)
			if image.get_width() > max_width:
				image.resize(max_width,maxi(1,roundi(float(image.get_height()) * max_width / image.get_width())))
			return {"png":Marshalls.raw_to_base64(image.save_png_to_buffer()),"width":image.get_width(),"height":image.get_height(),"viewport":_rect(get_tree().root.get_visible_rect())}
		"input":
			return await _input_command(args)
	return {"error":"unknown operation"}

func _input_command(args: Dictionary) -> Dictionary:
	var kind = str(args.get("kind",""))
	var duration = clampi(int(args.get("hold_ms",80)),0,2000)
	var point = Vector2(float(args.get("x",0)),float(args.get("y",0)))
	var event: InputEvent
	var release: InputEvent
	if kind == "key":
		var code = OS.find_keycode_from_string(str(args.get("name","")))
		if code == KEY_NONE:
			return {"error":"unknown key"}
		var key = InputEventKey.new()
		key.keycode = code
		key.physical_keycode = code
		key.pressed = true
		event = key
		release = key.duplicate()
		release.set("pressed", false)
	elif kind == "action":
		var action = StringName(args.get("name",""))
		if not InputMap.has_action(action):
			return {"error":"unknown InputMap action"}
		var press = InputEventAction.new()
		press.action = action
		press.pressed = true
		event = press
		release = press.duplicate()
		release.set("pressed", false)
	elif kind == "click":
		var click = InputEventMouseButton.new()
		click.position = point
		click.global_position = point
		click.button_index = clampi(int(args.get("button",1)),1,3)
		click.pressed = true
		event = click
		release = click.duplicate()
		release.set("pressed", false)
	elif kind == "move":
		var motion = InputEventMouseMotion.new()
		motion.position = point
		motion.global_position = point
		event = motion
	else:
		return {"error":"unknown input kind"}
	Input.parse_input_event(event)
	Input.flush_buffered_events()
	if release != null:
		await get_tree().create_timer(float(duration)/1000.0,true,false,true).timeout
		Input.parse_input_event(release)
		Input.flush_buffered_events()
	return {"sent":true,"kind":kind,"hold_ms":duration,"note":"Input dispatched; verify game state separately."}

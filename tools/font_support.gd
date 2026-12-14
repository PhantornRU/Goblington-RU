extends Node

const GAME_UI := "res://v2/ui/ui.gd"
const GameplayText := preload("ru_gameplay.gd")
const UI_SOURCE := "res://v2/art/ui/goblington.ttf"
const PASSAGE_SOURCE := "res://fonts/passage_7_basic_v2/Passage 7 Basic.ttf"

var _fonts: Array[Font] = []
var names := NamePool.new()
var _ui_script: GDScript
var _loc: Node
var _db: Node

func _enter_tree() -> void:
	var custom_dir := OS.get_executable_path().get_base_dir().path_join("Goblington-RU")
	names.configure(get_tree().root, custom_dir.path_join("goblin_names.json"))
	_ui_script = load(GAME_UI) as GDScript
	var supplement := custom_dir.path_join("cyrillic-ui.ttf")
	_attach(load(UI_SOURCE) as FontFile, supplement)
	if _ui_script != null:
		var store: Dictionary = _ui_script.call("_store")
		# The shared FontVariation switches between these cached FontFiles.
		for key: String in ["font_pixel", "font_clear"]:
			var base := store.get(key) as FontFile
			if base == null:
				base = _ui_script.call("_font_pixel_file" if key == "font_pixel" else "_font_clear_file") as FontFile
				store[key] = base
			_attach(base, supplement)
	_attach(load(PASSAGE_SOURCE) as FontFile, custom_dir.path_join("cyrillic-passage.ttf"))
	_loc = get_tree().root.get_node_or_null("L")
	_db = get_tree().root.get_node_or_null("DB")
	if _loc != null:
		_loc.connect("language_changed", _register_ware_forms)
	_register_ware_forms()
	get_tree().node_added.connect(_on_node_added)


func babble(text: String) -> String:
	return GameplayText.babble(text)


func ware_form(id: String, count: int, fallback: String) -> String:
	return GameplayText.ware_form(id, count, fallback)


func _register_ware_forms() -> void:
	if _ui_script == null or _db == null or _loc == null or _loc.get("lang") != "ru":
		return
	var aliases: Dictionary = _ui_script.call("_ware_names")
	var changed := false
	for id: String in GameplayText.WARES:
		if _db.call("icon", id) == null:
			continue
		for form: String in GameplayText.WARES[id]:
			if not aliases.has(form):
				aliases[form] = id
				changed = true
	if changed:
		var regex_cache: Dictionary = _ui_script.get("_ware_rx")
		regex_cache.erase("ru")

func _attach(base: FontFile, path: String) -> void:
	if base == null:
		push_error("Goblington-RU: the original font could not be loaded.")
		return
	var data := FileAccess.get_file_as_bytes(path)
	if data.is_empty():
		push_error("Goblington-RU: could not read " + path)
		return
	var cyrillic := FontFile.new()
	cyrillic.data = data
	cyrillic.allow_system_fallback = false
	cyrillic.antialiasing = base.antialiasing
	cyrillic.hinting = base.hinting
	cyrillic.subpixel_positioning = base.subpixel_positioning
	cyrillic.force_autohinter = base.force_autohinter
	cyrillic.oversampling = base.oversampling
	cyrillic.multichannel_signed_distance_field = base.multichannel_signed_distance_field
	cyrillic.msdf_size = base.msdf_size
	cyrillic.msdf_pixel_range = base.msdf_pixel_range
	cyrillic.generate_mipmaps = base.generate_mipmaps
	var fallbacks := base.fallbacks.duplicate()
	fallbacks.push_front(cyrillic)
	base.fallbacks = fallbacks
	_fonts.append(base)

func _exit_tree() -> void:
	var loc := get_node_or_null("/root/L")
	if loc == null or loc.get("lang") != "ru":
		return
	var translation := loc.get("_tr") as Translation
	if translation != null:
		TranslationServer.remove_translation(translation)
		loc.set("_tr", null)

func _on_node_added(node: Node) -> void:
	if not node is CanvasLayer:
		return
	var script := node.get_script() as Script
	if script != null and script.resource_path in ["res://v2/ui/hud.gd", "res://v2/ui/hud.gdc"]:
		_wrap_hint_row.call_deferred(node)

func _wrap_hint_row(hud: Node) -> void:
	if not is_instance_valid(hud):
		return
	var loc := get_node_or_null("/root/L")
	if loc == null or loc.get("lang") != "ru":
		return
	var old_row := hud.get("hint_row") as HBoxContainer
	var viewport := hud.get("root") as Control
	if old_row == null or viewport == null:
		return

	var flow := HintRows.new()
	flow.viewport = viewport
	flow.locale = loc
	flow.mouse_filter = old_row.mouse_filter
	flow.visible = old_row.visible
	flow.size_flags_horizontal = old_row.size_flags_horizontal
	flow.size_flags_vertical = old_row.size_flags_vertical
	flow.child_entered_tree.connect(flow.trim_padding)
	var listeners := old_row.visibility_changed.get_connections()
	hud.set("hint_row", flow)
	old_row.replace_by(flow)
	for connection: Dictionary in listeners:
		var callback: Callable = connection["callable"]
		if not flow.visibility_changed.is_connected(callback):
			flow.visibility_changed.connect(callback, connection["flags"])
	old_row.queue_free()
	viewport.resized.connect(func() -> void:
		flow.update_minimum_size()
		flow.queue_sort()
		hud.call_deferred("_fit_key_line")
	)
	hud.call_deferred("_fit_key_line")


class HintRows extends Container:
	const INNER_GAP := 3.0
	const PAIR_GAP := 7.0
	const ROW_GAP := 3.0
	const SIDE_MARGINS := 24.0

	var viewport: Control
	var locale: Node

	func trim_padding(child: Node) -> void:
		if child is Label and locale.get("lang") == "ru":
			child.text = child.text.trim_suffix("   ")

	func _get_minimum_size() -> Vector2:
		return _arrange(false)

	func _notification(what: int) -> void:
		if what == NOTIFICATION_SORT_CHILDREN:
			_arrange(true)

	func _arrange(place: bool) -> Vector2:
		var room := INF
		var gap := INNER_GAP
		if is_instance_valid(locale) and locale.get("lang") == "ru":
			gap = PAIR_GAP
			if is_instance_valid(viewport) and viewport.size.x > SIDE_MARGINS:
				room = viewport.size.x - SIDE_MARGINS

		var rows: Array[Dictionary] = []
		var row_entries: Array[Dictionary] = []
		var row_size := Vector2.ZERO
		var children := get_children()
		for index in range(0, children.size(), 2):
			var pair: Array[Control] = []
			var pair_size := Vector2.ZERO
			for child in children.slice(index, index + 2):
				var control := child as Control
				if control == null or not control.visible:
					continue
				var extent := control.get_combined_minimum_size()
				pair_size.x += extent.x + (INNER_GAP if not pair.is_empty() else 0.0)
				pair_size.y = maxf(pair_size.y, extent.y)
				pair.append(control)
			if pair.is_empty():
				continue
			if not row_entries.is_empty() and row_size.x + gap + pair_size.x > room:
				rows.append({"entries": row_entries, "extent": row_size})
				row_entries = []
				row_size = Vector2.ZERO
			var x := row_size.x + (gap if not row_entries.is_empty() else 0.0)
			for control in pair:
				var extent := control.get_combined_minimum_size()
				row_entries.append({"child": control, "x": x, "width": extent.x})
				x += extent.x + INNER_GAP
			row_size.x = x - INNER_GAP
			row_size.y = maxf(row_size.y, pair_size.y)
		if not row_entries.is_empty():
			rows.append({"entries": row_entries, "extent": row_size})

		var bounds := Vector2.ZERO
		for row in rows:
			var extent: Vector2 = row["extent"]
			if place:
				var left := floorf(maxf(0.0, size.x - extent.x) * 0.5)
				for entry: Dictionary in row["entries"]:
					fit_child_in_rect(entry["child"], Rect2(
						left + entry["x"], bounds.y, entry["width"], extent.y
					))
			bounds.x = maxf(bounds.x, extent.x)
			bounds.y += extent.y + ROW_GAP
		bounds.y = maxf(0.0, bounds.y - ROW_GAP)
		return bounds

class NamePool extends RefCounted:
	const GOBLINS := "res://v2/data/goblins.gd"

	var _root: Window
	var _goblins: GDScript
	var _first := PackedStringArray()
	var _byname := PackedStringArray()
	var _pattern := RegEx.new()
	var _markup := RegEx.new()
	var _stock := {}

	func configure(root: Window, data_file: String) -> void:
		_root = root
		var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(data_file))
		if not data is Dictionary:
			push_error("Goblington-RU: could not read the goblin name lists.")
			return
		_first = PackedStringArray(data.get("names", []))
		_byname = PackedStringArray(data.get("by_names", []))
		_goblins = load(GOBLINS) as GDScript
		if _first.is_empty() or _byname.is_empty() or _goblins == null:
			push_error("Goblington-RU: missing data for goblin names.")
			return

		var constants := _goblins.get_script_constant_map()
		var components := PackedStringArray()
		for part: String in ["NAME_A", "NAME_B", "NAME_C", "NAME_D"]:
			components.append("(?:" + "|".join(PackedStringArray(constants[part])) + ")")
		var epithets := "|".join(PackedStringArray(constants["EPITHETS"]))
		var regex := "(?<![\\p{L}\\p{N}_])" + "".join(components) + "(?: (?:" + epithets + "))?(?![\\p{L}\\p{N}_])"
		if _pattern.compile(regex) != OK:
			push_error("Goblington-RU: could not match the game's generated names.")
		_markup.compile("(?is)\\[img(?:[= ][^\\]]*)?\\].*?\\[/img\\]|\\[[^\\]]*\\]")

	func may_have_name(text: String) -> bool:
		return _pattern.is_valid() and _pattern.search(text) != null

	func display(raw: String) -> String:
		if not _pattern.is_valid():
			return raw
		var match_ := _pattern.search(raw)
		if match_ == null or match_.get_start() != 0 or match_.get_end() != raw.length():
			return raw
		return _localize(raw, false)

	func mentions(text: String) -> String:
		if not _pattern.is_valid():
			return text
		var matches := _pattern.search_all(text)
		if matches.is_empty():
			return text
		var tags := _markup.search_all(text)
		var tag_index := 0
		var at := 0
		var result := PackedStringArray()
		for match_ in matches:
			var begin := match_.get_start()
			var end := match_.get_end()
			while tag_index < tags.size() and tags[tag_index].get_end() <= begin:
				tag_index += 1
			if tag_index < tags.size() and tags[tag_index].get_start() < end:
				continue
			var raw := match_.get_string()
			var localized := _localize(raw, true)
			if localized != raw:
				result.append(text.substr(at, begin - at))
				result.append(localized)
				at = end
		if result.is_empty():
			return text
		result.append(text.substr(at))
		return "".join(result)

	func _localize(raw: String, live_only: bool) -> String:
		var split := raw.find(" ")
		var found := false
		var abbreviated := false
		var game := _root.get_node_or_null("Game")
		if game != null:
			var goblins: Variant = game.get("goblins")
			if goblins is Array:
				for goblin: Variant in goblins:
					if not is_instance_valid(goblin):
						continue
					var name := str(goblin.get("gname"))
					var exact := name == raw
					if not exact and not (split < 0 and name.begins_with(raw + " ")):
						continue
					var rng := goblin.get("_rng") as RandomNumberGenerator
					if rng == null or _original_name(rng.seed) != name:
						return raw
					found = found or exact
					abbreviated = abbreviated or not exact
		if live_only and not found and not abbreviated:
			return raw

		var base := raw if split < 0 else raw.left(split)
		var stamp := base.sha256_text()
		var first := _first[stamp.left(8).hex_to_int() % _first.size()]
		if abbreviated and not found:
			return first
		var last := _byname[stamp.substr(8, 8).hex_to_int() % _byname.size()]
		if split >= 0:
			var epithet := raw.substr(split + 1)
			var loc := _root.get_node_or_null("L")
			if loc != null:
				var translated := str(loc.call("z", epithet))
				if translated != epithet:
					last = translated
		return first + " " + last

	func _original_name(seed_value: int) -> String:
		if not _stock.has(seed_value):
			var rng := RandomNumberGenerator.new()
			rng.seed = seed_value
			_stock[seed_value] = _goblins.call("make_name", rng)
		return _stock[seed_value]

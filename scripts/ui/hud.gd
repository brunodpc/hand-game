extends CanvasLayer
class_name GameHUD

## HUD/toolbar. Não conhece regras: só emite intenções e recebe valores.

signal tower_selected(index: int)
signal start_wave_pressed
signal restart_pressed

@onready var _credits_label: Label = $Root/Margin/Layout/TopBar/CreditsLabel
@onready var _lives_label: Label = $Root/Margin/Layout/TopBar/LivesLabel
@onready var _wave_label: Label = $Root/Margin/Layout/TopBar/WaveLabel
@onready var _start_button: Button = $Root/Margin/Layout/TopBar/StartButton
@onready var _toolbar: HBoxContainer = $Root/Margin/Layout/Toolbar
@onready var _game_over: CenterContainer = $Root/GameOver
@onready var _game_over_title: Label = $Root/GameOver/Panel/Layout/Title
@onready var _game_over_message: Label = $Root/GameOver/Panel/Layout/Message
@onready var _restart_button: Button = $Root/GameOver/Panel/Layout/RestartButton

var _tower_defs: Array = []
var _buttons: Array[Button] = []
var _cards: Array[Control] = []
var _credits := 0


func _ready() -> void:
	_start_button.pressed.connect(_on_start_pressed)
	_restart_button.pressed.connect(_on_restart_pressed)
	_game_over.visible = false


func setup_towers(tower_defs: Array) -> void:
	_tower_defs = tower_defs
	for button in _buttons:
		button.queue_free()
	_buttons.clear()
	_cards.clear()

	for i in _tower_defs.size():
		var tower := _tower_defs[i] as TowerData
		if tower == null:
			continue

		var button := Button.new()
		button.tooltip_text = "%s\n%s" % [tower.display_name, tower.description]
		button.toggle_mode = true
		button.focus_mode = Control.FOCUS_NONE
		if tower.hud_card != null:
			_build_card_button(button, tower, i)
		else:
			button.text = "%d · %s — %d" % [i + 1, tower.display_name, tower.cost]
			button.custom_minimum_size = Vector2(160.0, 54.0)
			button.add_theme_font_size_override("font_size", 17)
			_cards.append(null)
		button.toggled.connect(_on_tower_button_toggled.bind(i))
		_toolbar.add_child(button)
		_buttons.append(button)

	set_selected(-1)
	set_credits(_credits)


func set_selected(index: int) -> void:
	for i in _buttons.size():
		_buttons[i].set_pressed_no_signal(i == index)
		_lift_card(i, i == index)
		var tower := _tower_defs[i] as TowerData
		if tower != null:
			# O botão selecionado continua clicável mesmo que os créditos
			# restantes sejam menores que o custo (a peça já foi paga no CATCH).
			_buttons[i].disabled = i != index and tower.cost > _credits
			_dim_card(i)


func set_credits(value: int) -> void:
	_credits = value
	_credits_label.text = "Créditos: %d" % value
	for i in _buttons.size():
		var tower := _tower_defs[i] as TowerData
		if tower != null:
			# A peça selecionada já foi paga no CATCH: mantém o botão clicável
			# para o jogador poder desmarcar e cancelar a colocação.
			_buttons[i].disabled = tower.cost > value and not _buttons[i].button_pressed
			_dim_card(i)


func set_lives(value: int) -> void:
	_lives_label.text = "Vidas: %d" % value


func set_wave(current: int, total: int) -> void:
	if current <= 0:
		_wave_label.text = "Onda: —/%d" % total
	else:
		_wave_label.text = "Onda: %d/%d" % [current, total]


func set_start_enabled(enabled: bool) -> void:
	_start_button.disabled = not enabled


func show_game_over(victory: bool) -> void:
	_game_over_title.text = "Você defendeu o núcleo!" if victory else "O núcleo caiu"
	_game_over_message.text = (
		"Todas as ondas foram eliminadas."
		if victory
		else "Os inimigos chegaram ao núcleo. Tente outra vez."
	)
	_game_over.visible = true


## Botão em formato de carta (Balatro): arte da carta + índice e custo embaixo.
func _build_card_button(button: Button, tower: TowerData, index: int) -> void:
	button.custom_minimum_size = Vector2(128.0, 176.0)

	var card := TextureRect.new()
	card.texture = tower.hud_card
	card.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	card.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	card.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	card.mouse_filter = Control.MOUSE_FILTER_IGNORE
	card.set_anchors_preset(Control.PRESET_FULL_RECT)
	card.offset_left = 6.0
	card.offset_right = -6.0
	card.offset_top = 6.0
	card.offset_bottom = -34.0
	card.pivot_offset = Vector2(50.0, 66.0)
	button.add_child(card)

	var label := Label.new()
	label.text = "%d · %s — %d" % [index + 1, tower.display_name, tower.cost]
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	label.add_theme_font_size_override("font_size", 13)
	label.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	label.offset_top = -30.0
	label.offset_bottom = -2.0
	button.add_child(label)
	_cards.append(card)


## Carta selecionada "sobe" e cresce um pouco, como no Balatro.
func _lift_card(index: int, lifted: bool) -> void:
	if index >= _cards.size():
		return
	var card := _cards[index]
	if card == null:
		return
	var tween := create_tween().set_parallel(true)
	tween.tween_property(card, "scale", Vector2.ONE * (1.08 if lifted else 1.0), 0.12)
	tween.tween_property(card, "rotation", deg_to_rad(-3.0) if lifted else 0.0, 0.12)


## Carta escurecida quando não há créditos para ela.
func _dim_card(index: int) -> void:
	if index < _cards.size() and _cards[index] != null:
		_cards[index].modulate = Color(0.45, 0.45, 0.5) if _buttons[index].disabled else Color.WHITE


func _on_tower_button_toggled(_pressed: bool, index: int) -> void:
	# Emite nos dois estados: desmarcar o botão selecionado cancela a colocação.
	tower_selected.emit(index)


func _on_start_pressed() -> void:
	start_wave_pressed.emit()


func _on_restart_pressed() -> void:
	restart_pressed.emit()

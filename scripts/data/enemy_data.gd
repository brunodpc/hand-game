extends Resource
class_name EnemyData

## Definição de um inimigo. O balanceamento vive em resources/enemies/*.tres.

@export var display_name := "Inimigo"
@export var max_health := 30.0
@export var speed := 3.0
@export var base_damage := 1
@export var reward := 6
@export var color := Color(0.9, 0.3, 0.3)
@export var radius := 0.3
@export var height := 0.7

@export_group("Visual")
## Cena visual opcional (ex.: ficha do Balatro). Quando preenchida, substitui a
## cápsula procedural. O pé do modelo deve ficar em y = 0.
@export var visual_scene: PackedScene
@export_range(0.1, 3.0, 0.05) var visual_scale := 1.0
## Raio usado para girar o nó "Rim" do modelo conforme o inimigo anda.
## 0 = não rola.
@export var roll_radius := 0.0
## Quique vertical enquanto anda (altura em unidades do mundo) e velocidade.
@export var bob_height := 0.0
@export var bob_speed := 10.0
## Balanço lateral (graus) para inimigos pesados.
@export_range(0.0, 20.0) var sway_degrees := 0.0

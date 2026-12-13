# 介面規格（唯一依據）

上半部是手寫約定，最下面的「API 一覽」由 `python tools/gen_interfaces.py` 從程式碼註解自動產生，請不要手動改。改了 method 簽名就重跑腳本並把結果一起 commit。

## 遊戲規則（簡易版）

- 沒有敵方角色，也沒有錢。玩家按數字鍵出擊貓咪，每種貓有自己的冷卻時間。
- 貓從左邊出發，走到右邊的城堡，進入射程後攻擊，直到城堡血量歸零。
- 城堡在 `Battle.timeLimit()` 幀內被摧毀就勝利，時間用完就失敗。
- 因為沒有敵人能讓貓離場，每隻貓有壽命 `UnitTable.lifetime(type)`，時間到就播消失動畫並讓出位置，場上同時最多 `UnitTable.poolSize()` 隻。

## 通用約定

- **座標**：x 為 0 到 511（左到右），y 為 0 到 255（上到下）。`Unit` 只存 x（左緣），y 由 `Renderer.groundY()` 減掉 sprite 高度算出。貓出生在 x = 0，城堡在右緣。
- **貓的編號 type**：0 到 4 預留，目前只用 0 與 1（`UnitTable.numCats()` = 2），編號不會因為數量改變而移動。
- **Unit 狀態**：`WALK` 0、`ATTACK` 1、`DYING` 2（壽命結束，播消失動畫，持續 `UnitTable.dyingFrames()` 幀）、`DEAD` 3（回收，欄位可重用）。
- **時間**：單位是幀，一幀等待 `Battle.frameMs()` 毫秒。
- **Battle.run 回傳**：1 勝、0 敗、-1 中途離開。
- **按鍵**：1 到 5 出擊對應的貓（目前 1、2 有效）、空白鍵確認、ESC 離開。
- **物件池**：`Battle` 建立長度 `UnitTable.poolSize()` 的 `Array` 裝 `Unit`。戰鬥中不要 `new` 或 `dispose` Unit，只用 `spawn()` 重用。

## 每幀流程（Battle.run）

1. `Input.poll()` 讀鍵，按對應的數字鍵就 `Battle.trySpawnCat()`（冷卻中或場上滿了會失敗）。
2. `Battle.tickCooldowns()` 讓每種貓的冷卻減 1。
3. 對每個 active 的 Unit 呼叫 `Unit.update(castle)`。
4. `Renderer.drawUnits()`、`Renderer.drawHud()`。
5. 城堡 `isDestroyed()` 就勝利，時間用完就失敗。

## 誰呼叫誰

- C 的 `Battle` 呼叫 A 與 B 的函式。
- A 不呼叫 B。B 只讀 `Unit`、`Castle` 的 getter。
- B 的畫面更新不能改遊戲狀態。

## 新增貓的種類

1. 在 `UnitTable.init()` 的保留位置補上那一列數值，並更新 `docs/balance.md`。
2. 把 `UnitTable.numCats()` 加 1。按鍵 1 到 5 已經對應貓 0 到 4，不用改 `Input`。
3. B 在 `Sprites.draw` 補上新貓的畫法。

## 想之後加回來的功能

第一版（含敵人、錢包、貓咪砲）的設計已經拿掉。要加回來時，建議先確認 M2 前能穩定跑完整關，再從「錢包」開始，因為它不影響其他 class。

## Jack 地雷

1. **迴圈裡不要用字串常數。** `"text"` 每執行一次就 `new` 一個 String，而且不會被釋放，幾百幀後 heap 就爆了。固定文字在畫面初始化時印一次，每幀只更新數字（`Output.printInt`），要補空白用 `Output.printChar(32)`。
2. **沒有 `else if`**，`else` 後面一定要接 `{`。
3. **`&` 和 `|` 不會短路。** `(t = null) | (t.getX() > 3)` 在 t 為 null 時會當機，要拆成巢狀 `if`。
4. **沒有運算優先順序**，運算式由左到右算，複合運算一律加括號。
5. **變數宣告（`var`）一定在函式最前面。**
6. **整數是 16 位元**，範圍 -32768 到 32767。`frame * 100` 這類乘法很容易溢位。
7. **沒有 `<=`、`>=`、`!=`**，用 `~(a < b)` 之類改寫。
8. **座標超出螢幕會 `Sys.error`。** `drawRectangle` 的 x 要在 0 到 511、y 在 0 到 255。
9. **螢幕文字只能英文與數字**（`Output` 的內建字型），原始碼註解也請用英文。
10. **一個檔案一個 class**，檔名必須和 class 名稱相同，所有檔案放在同一個資料夾。
11. **沒有垃圾回收**：`new` 出來的東西要自己 `dispose()`。

## 修改介面的流程

1. 開 issue，標 `interface`，說明要改什麼、誰會受影響。
2. 三人都同意。
3. 同一個 PR 內改程式碼、重跑 `tools/gen_interfaces.py`、更新使用到的地方。

## API 一覽

<!-- BEGIN GENERATED -->

### Main

Entry point. Owns the top-level flow: world map -> battle -> result -> world map. Owner: C.

| 種類 | 簽名 | 說明 |
|---|---|---|
| function | `void main()` | Program entry. Initialises shared tables, then loops through the screens until the player quits. |

### WorldMap

Level map screen. Logic: C. Drawing: B (Renderer.drawWorldMap). Only one level for now.

| 種類 | 簽名 | 說明 |
|---|---|---|
| function | `int levelCount()` | Number of levels available on the map. |
| function | `int run()` | Shows the map and waits for the player. Returns the chosen level (1 and up), or -1 if the player quits. |

### ResultScreen

Win / lose screen shown after a battle. Owner: C (animations come from B's Anim class).

| 種類 | 簽名 | 說明 |
|---|---|---|
| function | `void run(int result)` | Plays the win (result = 1) or lose (result = 0) animation, then waits for SPACE. Returns when the player confirms. |

### Battle

One battle: owns the game loop, the unit pool and the castle. Owner: C. Rules: the player deploys cats with the number keys (each type has a cooldown) and wins by destroying the castle before Battle.timeLimit() frames run out. Calls A (Unit, Castle, UnitTable) for logic and B (Renderer, Anim) for drawing.

| 種類 | 簽名 | 說明 |
|---|---|---|
| function | `int WIN()` | Result code: player won. |
| function | `int LOSE()` | Result code: player lost (time ran out). |
| function | `int QUIT()` | Result code: player pressed ESC. |
| function | `int RUNNING()` | Internal marker meaning the battle is still going. |
| function | `int frameMs()` | Milliseconds per frame (passed to Sys.wait). |
| function | `int timeLimit()` | Frames the player has to destroy the castle. Placeholder number; raise it to make the level easier. |
| function | `int run(int level)` | Runs one whole battle for the given level (1 and up). Returns WIN() = 1, LOSE() = 0 or QUIT() = -1. |
| function | `boolean trySpawnCat(Array units, int n, Array cooldowns, int catType)` | Tries to deploy a cat of type catType (0 to numCats() - 1). Fails when the type is still on cooldown or no pool slot is free. On success the unit is spawned and the cooldown starts. Returns true if deployed. |
| function | `Unit freeUnit(Array units, int n)` | Returns the first inactive unit in the pool, or null if the pool is full. |
| function | `void tickCooldowns(Array cooldowns)` | Counts every cat deploy cooldown down by one frame (stops at 0). |

### Input

Keyboard helper with edge detection. Owner: C. Key codes: SPACE 32, digits 1..5 are 49..53, ESC 140.

| 種類 | 簽名 | 說明 |
|---|---|---|
| function | `void init()` | Resets edge detection. Call once at program start. |
| function | `int poll()` | Call once per frame. Returns a key code only on the frame the key goes down; a held key returns 0 afterwards. |
| function | `int spawnIndex(int key)` | Returns 0 to 4 for keys 1 to 5 (cat type to spawn), otherwise -1. Battle ignores types at or above UnitTable.numCats(). |
| function | `boolean isConfirm(int key)` | True for SPACE (confirm). |
| function | `boolean isEsc(int key)` | True for ESC (quit). |

### Unit

One deployed cat. Units live in a fixed pool created by Battle and are re-used with spawn(); never new/dispose them mid-battle. Owner: A. Stats come from UnitTable; B draws a unit from getType(), getState(), getFrame() and getX(). A cat spawns at the left edge (x = 0), walks to the castle, attacks it, and leaves when its lifetime runs out.

| 種類 | 簽名 | 說明 |
|---|---|---|
| function | `int WALK()` | State: walking toward the castle. |
| function | `int ATTACK()` | State: attacking the castle (windup, hit or cooldown). |
| function | `int DYING()` | State: lifetime over, playing the leaving animation. Lasts UnitTable.dyingFrames() frames. |
| function | `int DEAD()` | State: finished, the pool slot is free again. |
| constructor | `Unit new()` | Creates an inactive pool slot. |
| method | `void spawn(int aType)` | (Re)initialises this slot as a fresh cat of aType at the left edge: state WALK, full lifetime, active. |
| method | `boolean isActive()` | True while this slot holds a live or leaving unit. |
| method | `int getType()` | Cat type (0 to numCats() - 1). |
| method | `int getX()` | Left edge in pixels (0 to 511). B derives y from Renderer.groundY(). |
| method | `int getState()` | One of WALK, ATTACK, DYING, DEAD. |
| method | `int getFrame()` | Frames spent in the current state, for animation frame selection (B). |
| method | `void update(Castle castle)` | Advances this unit by one frame. castle is the target. A decides the rules: walk until in range, then attack every UnitTable.attackInterval frames with castle.takeDamage(UnitTable.attack(type)), and switch to DYING when the lifetime is used up. Placeholder body: counts lifetime, walks, stops at the castle, never attacks. |
| method | `void dispose()` | Frees this object. |

### UnitTable

Stat tables for the cat types, plus global limits. Owner: A. Call init() once at start. Values below are PLACEHOLDERS: replace them with docs/balance.md. Cat ids are 0 to maxCatTypes() - 1. Only the first numCats() are in use now; the rest are reserved rows. To add a cat: fill its row in init(), then raise numCats() by one. Ids never shift. Time is counted in frames, distance in pixels.

| 種類 | 簽名 | 說明 |
|---|---|---|
| function | `void init()` | Fills the tables. Must run before any other UnitTable function that reads stats. |
| function | `void set(int type, int cooldown, int speed, int attack, int range, int interval, int width, int lifetime)` | Writes one table row. Used by init() only. |
| function | `int numCats()` | Cat types currently in use: types 0 to numCats() - 1. Raise it (up to maxCatTypes()) when a row is added. |
| function | `int maxCatTypes()` | Reserved capacity for cat types (rows in every table, number keys 1 to 5). |
| function | `int poolSize()` | Size of the shared unit pool: most cats that can be on screen at once. |
| function | `int dyingFrames()` | Frames the disappearing animation lasts (a Unit stays DYING that long). |
| function | `int cooldown(int type)` | Frames before the same cat type can be deployed again. |
| function | `int speed(int type)` | Pixels moved per frame. |
| function | `int attack(int type)` | Damage dealt to the castle per hit. |
| function | `int range(int type)` | Attack reach in pixels, measured from the unit's front edge to the castle. |
| function | `int attackInterval(int type)` | Frames between two hits. |
| function | `int width(int type)` | Sprite and hit-box width in pixels. |
| function | `int lifetime(int type)` | Frames a deployed cat stays on the field before it leaves (there are no enemies to remove it). |

### Castle

The enemy castle on the right edge: the cats' only target. Owner: A. Cats walk until they reach getX() and then attack it.

| 種類 | 簽名 | 說明 |
|---|---|---|
| function | `int width()` | Width of the castle in pixels. |
| function | `int hpFor(int level)` | Starting HP of the castle for a level (1 and up). Placeholder number. |
| constructor | `Castle new(int aMaxHp)` | Creates a castle with full HP. |
| method | `int getX()` | Left edge of the castle in pixels. Attackers stop here. |
| method | `int getHp()` | Current HP. |
| method | `int getMaxHp()` | Starting HP. |
| method | `void takeDamage(int dmg)` | Subtracts dmg, never below 0. |
| method | `boolean isDestroyed()` | True once HP has reached 0. |
| method | `void dispose()` | Frees this object. |

### Renderer

All battle drawing. Owner: B. Placeholder bodies draw plain boxes so the pipeline runs end to end. Rule: Battle calls drawUnits and drawHud EVERY frame, so they must stay cheap: redraw only what changed. Rule: never put a string constant inside code that runs every frame (see docs/interfaces.md, Jack pitfalls).

| 種類 | 簽名 | 說明 |
|---|---|---|
| function | `void init()` | Allocates the per-slot cache. Call once at program start (after nothing else; UnitTable.init is not required). |
| function | `int groundY()` | y pixel of the ground line. Units stand on it: their top is groundY() minus the sprite height. |
| function | `void drawBackground()` | Clears the screen and draws the ground line and the fixed HUD labels (strings are fine here: it runs once). Also forgets what was drawn before. |
| function | `void drawCastle(Castle c)` | Draws the castle standing on the ground at its x. Called once per battle, and again if its look must change. |
| function | `void drawUnits(Array units, int n)` | Erases what was drawn for the first n pool slots last frame, then draws every active unit using its getType, getState, getFrame and getX. Erasing everything before drawing anything keeps overlapping units from wiping each other. A unit that just became inactive must disappear. |
| function | `void drawHud(Castle castle, Array cooldowns, int framesLeft)` | Updates the numbers on the HUD: castle HP, frames left in the battle, and for each cat type 0 to numCats() - 1 the frames left on its deploy cooldown (cooldowns[type]). Placeholder body prints plain numbers. |
| function | `void printNum(int row, int col, int value)` | Prints value at (row, col) padded with spaces to 5 characters, so shorter numbers erase longer ones. |
| function | `void drawWorldMap(int levelCount, int selected)` | Draws the level map: levelCount level markers with the one at index selected (1 and up) highlighted. |

### Sprites

Sprite drawing for units. Owner: B. Placeholder bodies draw plain boxes; replace them with real pictures or shapes. Sprite width comes from UnitTable.width(type). The unit's top-left corner is the point (x, y).

| 種類 | 簽名 | 說明 |
|---|---|---|
| function | `int height(int type)` | Sprite height in pixels for this unit type. |
| function | `void draw(int type, int state, int frame, int x, int y)` | Draws the picture for (type, state, frame) with its top-left corner at (x, y). state is a Unit state constant and frame is Unit.getFrame(), used to pick the walk, attack or death animation frame. Placeholder body: a filled box that blinks while dying. |
| function | `void erase(int type, int x, int y)` | Clears the area a sprite of this type covered with its top-left corner at (x, y). |

### Anim

Full-screen animations that block until they finish. Owner: B. Unit walk, attack and death animations are NOT here: they are chosen by Sprites.draw from state and frame. Placeholder bodies only print a line of text.

| 種類 | 簽名 | 說明 |
|---|---|---|
| function | `void playIntro(int level)` | Entrance animation before a battle starts. Returns when finished. |
| function | `void playWin()` | Victory animation (a good place for the castle falling apart). Returns when finished. |
| function | `void playLose()` | Defeat animation. Returns when finished. |

<!-- END GENERATED -->

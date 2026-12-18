# 介面規格（唯一依據）

上半部是手寫約定，最下面的「API 一覽」由 `python tools/gen_interfaces.py` 從程式碼註解自動產生，請不要手動改。改了 method 簽名就重跑腳本並把結果一起 commit。

## 遊戲規則（簡易版）

- 沒有敵方角色。敵方城堡在畫面**左邊**（x = 32，不貼邊），我方主堡是**右邊**的一支旗子（`Castle.homeX()` = 464，樣式和失敗動畫的旗子相同）。貓從旗子底下出生，往左走，進入射程後就停下來一直攻擊城堡。
- 金錢每幀增加 `Battle.moneyPerFrame()`，上限 `Battle.maxMoney()`，起始 `Battle.startMoney()`。每種貓有價格與冷卻。
- 數字鍵 1 到 5 或左右方向鍵**選貓**（目前 1、2 有效，左右會循環），空白鍵**出擊**選中的貓。場上滿了再按出擊，畫面中間偏上會顯示 `CAT LIMIT REACHED!` 約 1.5 秒。
- 貓**沒有壽命**，出擊後會一直留在場上。場上同時最多 `UnitTable.poolSize()` 隻，滿了就不能再出擊。
- 城堡血量歸零就勝利；`Battle.timeLimit()` 秒用完就失敗。暫停時計時也會停。
- P 開暫停選單（Resume Game / Main Menu），ESC 直接回地圖。在地圖按 ESC 會顯示結束畫面（`Main.showEnding`）後結束程式。
- 共 `WorldMap.levelCount()` = 5 關，地圖一開始就顯示全部 5 關，但只開放第 1 關；打贏目前最新的一關就開放下一關。游標不能移到未開放的關卡，往那邊按右鍵會顯示 `NOT UNLOCKED YET!` 約 1.5 秒（`Renderer.drawLockedNotice`）。

## 戰鬥畫面配置

- 第 1 列（不貼螢幕上緣）：左上角是 `[P] PAUSE` 按鈕（Hack 沒有滑鼠，這是提示按 P 的外框），正中間是剩餘時間 `TIME M:SS`，右上角是 `Money: 目前/上限`。分隔線在 y = 27。
- 第 3 列：操作提示 `1-5 or LEFT/RIGHT: choose cat   SPACE: deploy`。
- 第 6 列：出擊上限提示（`Renderer.drawNotice`）。暫停選單在 y = 51 到 147。
- 地面是一條路：前緣是 `Renderer.groundY()` = 180，後緣是 `Renderer.roadTop()` = 172。每層貓的腳都落在路上（深度 0 在 y 179，深度 3 在 y 173）。城堡和我方旗子站在路中間 `Renderer.roadMid()` = 176。
- 城堡在左邊，血量文字與血條在城堡上方，跟著城堡的 x 對齊。我方旗子的旗桿被走過的貓擦掉時，`drawUnits` 每幀會補回被擦掉的路後緣線，並在後兩層和前兩層的貓之間重畫旗桿（後面的貓在旗桿後、前面的在旗桿前）。
- 貓有深度：深度 0 站在地面線上，每往後一層往上畫 `Renderer.laneStep()` = 2 像素（視角平一點，後面的貓不會看起來像站在前面貓的頭上），同時往右畫 `Renderer.laneShift()` = 4 像素（只影響畫面，不影響攻擊位置），從最後一層畫到最前面。
- 貓的線條是 2 像素粗；每隻貓先把身體和耳朵塗白再畫線，所以前面的貓會擋住後面的貓。新增貓的圖時也要照這個做（`Sprites.fillWhite`）。
- 第 18 到 20 列是下方的貓卡片：名稱、價格、冷卻，選中的那張有 `*` 與外框。

## 通用約定

- **座標**：x 為 0 到 511（左到右），y 為 0 到 255（上到下）。`Unit` 只存 x（左緣），y 由 `Renderer.groundY()` 減掉 sprite 高度算出。貓出生時置中在旗桿下（x = `Castle.homeX()` - 寬度 / 2），城堡左緣在 x = 32。
- **貓的編號 type**：0 到 4 預留，目前只用 0 與 1（`UnitTable.numCats()` = 2），編號不會因為數量改變而移動。
- **深度 depth**：0 到 `poolSize() - 1`，召喚時由 `Battle.pickDepth()` 從沒有貓的深度中隨機挑（`Battle.random()` 是自製亂數），所以不會有兩隻貓完全疊在一起。只影響畫面，不影響攻擊。
- **Unit 狀態**：`WALK` 0、`ATTACK` 1、`DYING` 2（消失動畫，持續 `UnitTable.dyingFrames()` 幀；目前沒有任何東西會觸發，留給之後的敵人）、`DEAD` 3（回收，欄位可重用）。
- **時間**：單位是幀，一幀等待 `Battle.frameMs()` 毫秒；時間限制以秒計，每 `Battle.framesPerSecond()` 幀算一秒。
- **Battle.run 回傳**：1 勝、0 敗（時間到）、-1 中途離開。
- **按鍵**：1 到 5 或左右鍵選貓、空白鍵出擊或確認、ENTER 確認、P 暫停、方向鍵選單移動、ESC 離開。
- **物件池**：`Battle` 建立長度 `UnitTable.poolSize()` 的 `Array` 裝 `Unit`。戰鬥中不要 `new` 或 `dispose` Unit，只用 `spawn()` 重用。

## 每幀流程（Battle.run）

1. `Input.poll()` 讀鍵：ESC 離開、P 暫停、數字鍵選貓、空白鍵 `Battle.trySpawnCat()`（冷卻中、錢不夠或場上滿了會失敗，成功回傳價格由 Battle 扣錢）。
2. 加錢，`Battle.tickCooldowns()` 讓每種貓的冷卻減 1。
3. 對每個 active 的 Unit 呼叫 `Unit.update(castle)`。
4. `Renderer.drawUnits()`、`drawHud()`、`drawMoney()`、`drawSelection()`、`drawTimer()`，全部只重畫有變的部分。
5. 城堡 `isDestroyed()` 就勝利。
6. 計時：剩餘秒數歸零就失敗。

## 誰呼叫誰

- C 的 `Battle` 呼叫 A 與 B 的函式。
- A 不呼叫 B。B 只讀 `Unit`、`Castle` 的 getter。
- B 的畫面更新不能改遊戲狀態。

## 新增貓的種類

1. 在 `UnitTable.init()` 的保留位置補上那一列數值，並更新 `docs/balance.md`。
2. 把 `UnitTable.numCats()` 加 1。按鍵 1 到 5 已經對應貓 0 到 4，不用改 `Input`。
3. B 在 `Sprites.draw` 補上新貓的畫法（type 3、4 目前還是舊的敵人圖案）。

## Jack 地雷

1. **字串常數會洩漏。** `"text"` 每執行一次就 `new` 一個 String，而且不會被釋放。每幀執行的程式碼裡完全不要用；固定文字一律用 `Renderer.say("text")` 印，它印完會 `dispose()`（只能傳字串常數，不能傳要留著用的字串）。每幀只更新數字（`Output.printInt`），要補空白用 `Output.printChar(32)`。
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

Full game entry point: WorldMap -> Battle -> ResultScreen loop. Winning a level opens the next one on the map. Pressing ESC on the map ends the game with a goodbye screen, so the program does not look frozen.

| 種類 | 簽名 | 說明 |
|---|---|---|
| function | `void showEnding()` | Goodbye screen shown when the player quits from the map: a framed banner in the middle of the screen. |

### WorldMap

Level map screen. Logic: C. Drawing: B (Renderer.drawWorldMap, which clears the screen itself). All levelCount() stages are always shown. Only level 1 is open at first, and winning the newest open level opens the next one. The cursor cannot move onto a locked stage: trying shows "NOT UNLOCKED YET!" for a moment.

| 種類 | 簽名 | 說明 |
|---|---|---|
| function | `void init()` | Opens only level 1. Call once at program start. |
| function | `int levelCount()` | Total number of levels in the game, all shown on the map. The castle gets stronger every level (Castle.hpFor). |
| function | `int unlockedCount()` | Number of open levels (1 to levelCount()): the player may choose level 1 to unlockedCount(). |
| function | `int noticeLoops()` | Map loops the "NOT UNLOCKED YET!" notice stays on screen (one loop is about 30 ms). |
| function | `void markCleared(int level)` | Call after a won battle. Winning the newest open level opens the next one (up to levelCount()). |
| function | `int run()` | Shows the map with every stage, starting on the newest open one. LEFT and RIGHT change the selected stage among the open ones (RIGHT onto a locked stage shows the notice instead), SPACE starts it, ESC quits. Returns the chosen level (1 and up), or -1 if the player quits. |

### ResultScreen

Win / lose screen shown after a battle. Owner: C (animations come from B's Anim class).

| 種類 | 簽名 | 說明 |
|---|---|---|
| function | `void run(int result)` | Plays the win (result = 1) or lose (result = 0) animation, then waits for SPACE. Returns when the player confirms. |

### Battle

One battle: owns the game loop, the unit pool, the castle and the money. Owner: C. Rules: money grows every frame up to maxMoney(); the player selects a cat with the number keys or LEFT/RIGHT and deploys the selected cat with SPACE (needs enough money and a finished cooldown); the player wins by destroying the enemy castle on the left and loses when the time limit runs out; P opens the pause menu (Resume Game / Main Menu). The clock stops while the game is paused.

| 種類 | 簽名 | 說明 |
|---|---|---|
| function | `int WIN()` | Result code: player won. |
| function | `int LOSE()` | Result code: player lost. |
| function | `int QUIT()` | Result code: player returned to main menu / pressed ESC. |
| function | `int RUNNING()` | Internal marker meaning the battle is still going. Also what pause() returns for "resume". |
| function | `int frameMs()` | Milliseconds per frame (passed to Sys.wait). |
| function | `int moneyPerFrame()` | Money added every frame (2 is about 66 per second). |
| function | `int noticeFrames()` | Frames the "CAT LIMIT REACHED!" notice stays on screen after a deploy fails because the field is full. |
| function | `int startMoney()` | Money at the start of a battle. |
| function | `int timeLimit()` | Battle time limit in seconds. Kept very large for now; lower it to make the game harder. |
| function | `int framesPerSecond()` | Frames counted as one second of the time limit (about 1000 / frameMs()). |
| function | `int maxMoney()` | Money never goes above this (keeps the HUD at 4 digits and the 16-bit integer safe). |
| function | `int run(int level)` | Runs one whole battle for the given level (1 and up). Returns WIN() = 1, LOSE() = 0 (time is up) or QUIT() = -1. |
| function | `Array makePool(int n)` | Creates the unit pool: an array of n inactive Units. |
| function | `Array makeCooldowns()` | Creates the cooldown array: one counter per cat type in use, all 0 (ready to deploy). |
| function | `void disposePool(Array units, int n)` | Disposes the first n units of the pool and then the pool array itself. |
| function | `int pause()` | Pauses the battle and displays a centered two-option menu: 0 = Resume Game (returns RUNNING()) 1 = Main Menu   (returns QUIT()) UP/DOWN (or LEFT/RIGHT) switches option, SPACE/ENTER confirms, P resumes, ESC quits to menu. |
| function | `int trySpawnCat(Array units, int n, Array cooldowns, int money, int catType)` | Tries to deploy a cat of type catType (0 to numCats() - 1). Fails when the type is on cooldown, money is below its price, or no pool slot is free. On success the unit is spawned in a random free depth lane (see pickDepth), the cooldown starts and the price is returned (0 or more); the caller subtracts it from its money. On failure returns -1 and changes nothing. |
| function | `Unit freeUnit(Array units, int n)` | Returns the first inactive unit in the pool, or null if the pool is full. |
| function | `void tickCooldowns(Array cooldowns)` | Counts every cat deploy cooldown down by one frame (stops at 0). |
| function | `int random(int n)` | Returns a pseudo-random number from 0 to n - 1 (n from 1 to 1009). Jack has no random numbers, so this is a small linear congruential generator that never overflows 16 bits: seed = (seed * 31 + 7) mod 1009. |
| function | `int mod(int a, int b)` | a mod b for a at least 0 and b at least 1. |
| function | `int pickDepth(Array units, int n)` | Chooses a depth lane (0 to n - 1) for a new cat: a random lane that no active unit is using, so cats never stand exactly on top of each other. There are as many lanes as pool slots, so a free slot always has a free lane. |
| function | `boolean laneTaken(Array units, int n, int lane)` | True if an active unit among the first n of the pool stands in the given depth lane. |

### Input

Keyboard helper with edge detection. Owner: C. Key codes: SPACE 32, ENTER 128, digits 1..5 are 49..53, P 80 or p 112, left 130, up 131, right 132, down 133, ESC 140.

| 種類 | 簽名 | 說明 |
|---|---|---|
| function | `void init()` | Resets edge detection. Call once at program start. |
| function | `int poll()` | Call once per frame. Returns a key code only on the frame the key goes down; a held key returns 0 afterwards. |
| function | `int spawnIndex(int key)` | Returns 0 to 4 for keys 1 to 5 (cat type to spawn), otherwise -1. Battle ignores types at or above UnitTable.numCats(). |
| function | `boolean isDeploy(int key)` | True for SPACE while fighting: deploy the selected cat. |
| function | `boolean isPause(int key)` | True for P or p: pause or resume. |
| function | `boolean isLeft(int key)` | True for the left arrow. |
| function | `boolean isUp(int key)` | True for the up arrow (pause menu navigation). |
| function | `boolean isRight(int key)` | True for the right arrow. |
| function | `boolean isDown(int key)` | True for the down arrow (pause menu navigation). |
| function | `boolean isConfirm(int key)` | True for SPACE (confirm). |
| function | `boolean isEnter(int key)` | True for ENTER (alternative confirm in menus). |
| function | `boolean isEsc(int key)` | True for ESC (quit). |

### Unit

One deployed cat. Units live in a fixed pool created by Battle and are re-used with spawn(); never new/dispose them mid-battle. Owner: A. Stats come from UnitTable; B draws a unit from getType(), getState(), getFrame() and getX(). A cat spawns under the home flag on the right, walks left toward the enemy castle on the left, and keeps attacking it until the battle ends. Cats have no lifetime: once deployed they stay on the field. DYING and DEAD are kept for a future cause of death. Each cat also has a depth (0 = front lane, larger = further back), chosen by Battle at spawn; B draws deeper cats higher up.

| 種類 | 簽名 | 說明 |
|---|---|---|
| function | `int WALK()` | State: walking toward the castle. |
| function | `int ATTACK()` | State: attacking the castle (windup, hit or cooldown). |
| function | `int DYING()` | State: playing the leaving animation (nothing triggers it yet). Lasts UnitTable.dyingFrames() frames. |
| function | `int DEAD()` | State: finished, the pool slot is free again. |
| constructor | `Unit new()` | Creates an inactive pool slot. |
| method | `void spawn(int aType, int aDepth)` | (Re)initialises this slot as a fresh cat of aType centered under the home flag (Castle.homeX()) in lane aDepth (0 = front): state WALK, active. |
| method | `boolean isActive()` | True while this slot holds a live or leaving unit. |
| method | `int getType()` | Cat type (0 to numCats() - 1). |
| method | `int getX()` | Left edge in pixels (0 to 511). B derives y from Renderer.groundY(). |
| method | `int getDepth()` | Depth lane given at spawn: 0 is the front, larger is further back. Only affects drawing. |
| method | `int getState()` | One of WALK, ATTACK, DYING, DEAD. |
| method | `int getFrame()` | Frames spent in the current state, for animation frame selection (B). |
| method | `void update(Castle castle)` | Advances this unit by one frame. castle is the target on the left edge. Walks left until within UnitTable.range(type) of the castle's right edge, then attacks every UnitTable.attackInterval(type) frames with castle.takeDamage(UnitTable.attack(type)). |
| method | `void dispose()` | Frees this object. |

### UnitTable

Stat tables for the cat types, plus global limits. Owner: A. Call init() once at start. Values match docs/balance.md. Cat ids are 0 to maxCatTypes() - 1. Only the first numCats() are in use now; the rest are reserved rows. To add a cat: fill its row in init(), then raise numCats() by one. Ids never shift. Time is counted in frames, distance in pixels, prices in money units.

| 種類 | 簽名 | 說明 |
|---|---|---|
| function | `void init()` | Fills the tables. Must run before any other UnitTable function that reads stats. |
| function | `void set(int type, int cost, int cooldown, int speed, int attack, int range, int interval, int width)` | Writes one table row. Used by init() only. |
| function | `int numCats()` | Cat types currently in use: types 0 to numCats() - 1. Raise it (up to maxCatTypes()) when a row is added. |
| function | `int maxCatTypes()` | Reserved capacity for cat types (rows in every table, number keys 1 to 5). |
| function | `int poolSize()` | Size of the shared unit pool: most cats that can be on screen at once. |
| function | `int dyingFrames()` | Frames the disappearing animation lasts (a Unit stays DYING that long). |
| function | `int cost(int type)` | Price to deploy this cat, in money units. |
| function | `int cooldown(int type)` | Frames before the same cat type can be deployed again. |
| function | `int speed(int type)` | Pixels moved per frame. |
| function | `int attack(int type)` | Damage dealt to the castle per hit. |
| function | `int range(int type)` | Attack reach in pixels, measured from the unit's front edge to the castle. |
| function | `int attackInterval(int type)` | Frames between two hits. |
| function | `int width(int type)` | Sprite and hit-box width in pixels. |

### Castle

The enemy castle on the left side (a little in from the edge): the cats' only target. Owner: A. Cats spawn under the player's flag on the right (homeX()), walk left until they reach the castle, and attack it.

| 種類 | 簽名 | 說明 |
|---|---|---|
| function | `int width()` | Width of the castle in pixels. |
| function | `int homeX()` | x of the player's home flag pole on the right side (not on the edge). Cats spawn centered under it. |
| function | `int hpFor(int level)` | Starting HP of the castle for a level (1 and up). |
| constructor | `Castle new(int aMaxHp)` | Creates a castle with full HP. |
| method | `int getX()` | Left edge of the castle in pixels (on the left side of the battlefield, a little in from the edge). |
| method | `int getHp()` | Current HP. |
| method | `int getMaxHp()` | Starting HP. |
| method | `void takeDamage(int dmg)` | Subtracts dmg, never below 0. |
| method | `boolean isDestroyed()` | True once HP has reached 0. |
| method | `void dispose()` | Frees this object. |

### Renderer

All battle drawing with fine-grained incremental updates (Battle Cats layout). Owner: B. Rule: Battle calls drawUnits, drawHud, drawMoney, drawSelection and drawTimer EVERY frame, so they redraw only what changed. Rule: never put a string constant inside code that runs every frame (see docs/interfaces.md, Jack pitfalls). Rule: print fixed text with Renderer.say("..."), which frees the string afterwards, so nothing leaks.

| 種類 | 簽名 | 說明 |
|---|---|---|
| function | `void init()` | Allocates per-slot and HUD caches. Call once at program start. |
| function | `void say(String s)` | Prints s at the cursor, then frees it. Pass ONLY a string constant such as Renderer.say("Hi"): Jack builds a new String every time a constant runs and never frees it, so this stops the leak. |
| function | `int groundY()` | y pixel of the ground line. Leaves y = 191..255 for the bottom cat deployment bar. |
| function | `int roadTop()` | y of the road's back edge line. The road is the strip between this line and groundY() (its front edge): the feet of every depth lane land inside it, so every cat stands on the road. |
| function | `int roadMid()` | y of the middle of the road. The enemy castle and the home flag stand on it. |
| function | `int laneStep()` | Pixels a unit is drawn higher for each depth lane behind the front one (lane 0 stands on the ground line). Kept small for a flat viewing angle, so cats behind never look like they stand on the heads of cats in front. |
| function | `int unitY(Unit u)` | Top y of unit u's sprite: on the ground line, raised by laneStep() for each depth lane. |
| function | `int laneShift()` | Pixels a unit is drawn further right for each depth lane behind the front one (drawing only, not combat). |
| function | `int unitX(Unit u)` | Left x of unit u's sprite: its real x moved right by laneShift() for each depth lane, so two cats standing at the same spot are both visible. Clamped so the sprite never leaves the screen. |
| function | `void drawBackground()` | Clears the screen, resets caches, and draws top bar, ground line, and bottom cat cards. |
| function | `void printCatName(int index)` | Prints the Battle Cats unit name for slot index (called once during drawBackground). |
| function | `void drawCastle(Castle c)` | Draws the left-edge enemy castle once and initializes its overhead HP text and bar. |
| function | `void drawCastleHpText(int hp, int maxHp)` | Updates ONLY the "cur/max" HP numbers above the castle HP bar (row 8, right after the "HP:" label). |
| function | `void drawCastleHpBar(Castle c)` | Updates ONLY the HP bar above the castle roof (y = 102..108) without redrawing the castle. |
| function | `void drawCooldownSlot(int index, int cd)` | Updates ONLY one cat's cooldown number and visual recharge bar inside its bottom card. |
| function | `void drawMoney(int money, int maxMoney)` | Updates ONLY the top-right money display "cur/max" (row 1, col 54) when money changed. |
| function | `void drawTimer(int seconds)` | Updates ONLY the top-center remaining time as "M:SS" (row 1, col 32) when it changed. Negative shows 0:00. |
| function | `void drawSelection(int selected)` | Updates ONLY the '*' marker and outer highlight border for the selected cat card. |
| function | `void drawPause(int selected)` | Draws the centered pause modal with two options: Resume Game (0) and Main Menu (1). |
| function | `void updatePauseCursor(int selected)` | Updates ONLY the '>' selection arrow inside the pause modal (no string literals). |
| function | `void clearPause()` | Erases the centered pause modal so nothing is left behind when the battle resumes. Units under it are redrawn by the next drawUnits; the notice is marked unknown so the next drawNotice redraws it if it is still showing. |
| function | `void drawNotice(boolean show)` | Shows (show = true) or hides the "CAT LIMIT REACHED!" notice a little above the middle of the screen (row 6, y = 66..76). Called every frame; draws only when the state changes. |
| function | `void drawLockedNotice(boolean show)` | Shows (show = true) or hides the "NOT UNLOCKED YET!" notice on the world map (row 7, y = 77..87, between the title and the stages). Called every map loop; draws only when the state changes. drawWorldMap resets it. |
| function | `int flagTop()` | Top y of the home flag pole. The flag hangs above the tallest cat, so cats only ever cross the pole. |
| function | `void drawHomeFlag()` | Draws the player's home flag at Castle.homeX(): a pole standing in the middle of the road with a square banner on its right, the same shape as the flag in Anim.playLose. Cats appear under it. |
| function | `void drawFlagPole()` | Redraws only the 2 px flag pole, standing in the middle of the road (units walking past erase it). |
| function | `void drawRectOutline(int x1, int y1, int x2, int y2)` | Helper: draws a 1px rectangle outline using the current Screen color. |
| function | `int computeBarFill(int cur, int max, int barWidth)` | Safely computes filled pixel width [0..barWidth] without 16-bit integer overflow. |
| function | `void drawUnits(Array units, int n)` | Erases what was drawn for the first n pool slots last frame, then draws every active unit from the back lane to the front lane (depth n - 1 down to 0), so cats in front are drawn over cats behind them. Also repairs the road's back edge under erased units and redraws the home flag pole between the back and front lanes. |
| function | `void drawHud(Castle castle, Array cooldowns)` | Incrementally updates ONLY the castle overhead HP (text + bar) and changed cat cooldown slots. |
| function | `int numDigits(int value)` | Returns character count of value when printed by Output.printInt. |
| function | `void printPaddedNum(int row, int col, int value, int width)` | Prints value at (row, col) padded with spaces to width characters (no string literals). |
| function | `void printRatio(int row, int col, int cur, int max, int totalWidth)` | Prints "cur/max" at (row, col), padded with spaces to totalWidth characters (no string literals). |
| function | `void drawWorldMap(int levelCount, int selected)` | Draws the level map: levelCount level markers with the one at index selected (1 and up) highlighted. |

### Sprites

Sprite drawing for units. Owner: B. Player cats (types 0-2) spawn on the right and face LEFT toward the enemy castle. Enemy units (types 3-4) spawn on the left and face RIGHT toward the player side. All coordinates stay strictly within [x, x + UnitTable.width(type) - 1] and [y, y + height(type) - 1]. Cats are drawn with 2 px lines. Each cat first fills its body (and ears) with white, then draws its lines, so a cat in front hides the lines of a cat behind it. Renderer.drawUnits draws from the back lane to the front lane for this.

| 種類 | 簽名 | 說明 |
|---|---|---|
| function | `int height(int type)` | Sprite height in pixels for each unit type. |
| function | `void draw(int type, int state, int frame, int x, int y)` | Draws the sprite for (type, state, frame) with its top-left corner at (x, y). |
| function | `void erase(int type, int x, int y)` | Clears the area a sprite covered with its top-left corner at (x, y). |
| function | `void drawOutline(int x1, int y1, int x2, int y2)` | Helper: draws a 1px black rectangle outline from (x1, y1) to (x2, y2). |
| function | `void thickLine(int x1, int y1, int x2, int y2)` | Helper: a 2 px thick line, the line from (x1, y1) to (x2, y2) plus the same line one pixel lower. |
| function | `void thickBox(int x1, int y1, int x2, int y2)` | Helper: a 2 px thick black rectangle outline from (x1, y1) to (x2, y2) (x1 + 3 < x2, y1 + 3 < y2). |
| function | `void fillWhite(int bx1, int by1, int bx2, int by2, int lx1, int rx1, int earW, int earTop)` | Helper: fills the body rectangle and the two ear rectangles with white, so this sprite hides whatever a unit behind it drew there. Leaves the color set to black for the lines that follow. |
| function | `void drawBasicCat(int x, int y, int w, int h, int state, int frame)` | Type 0: Basic Cat facing LEFT (tail on right, chomp and claws on left). Designed for 20 x 22 px. |
| function | `void drawTankCat(int x, int y, int w, int h, int state, int frame)` | Type 1: Tank Cat facing LEFT (tall wall body with a calm face and a ground slam). Designed for 20 x 32 px. |
| function | `void drawAxeCat(int x, int y, int w, int h, int state, int frame)` | Type 2: Axe Cat facing LEFT (helmet band, axe in the left hand). Designed for 20 x 24 px. |
| function | `void drawDoge(int x, int y, int w, int h, int state, int frame)` | Type 3: Enemy Doge facing RIGHT (tail on left, snout and bite on right). |
| function | `void drawHeavyEnemy(int x, int y, int w, int h, int state, int frame)` | Type 4+: Heavy Enemy facing RIGHT (bulky Hippoe-style beast with right-facing jaw). |

### Anim

Full-screen animations that block until they finish. Owner: B. Unit walk, attack and death animations are NOT here: they are chosen by Sprites.draw from state and frame.

| 種類 | 簽名 | 說明 |
|---|---|---|
| function | `void playIntro(int level)` | Entrance animation before a battle starts. Returns when finished. |
| function | `void playWin()` | Victory animation (castle falling apart). Returns when finished. |
| function | `void playLose()` | Defeat animation. Returns when finished. |

<!-- END GENERATED -->

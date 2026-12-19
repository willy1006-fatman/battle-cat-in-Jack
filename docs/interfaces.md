# 介面規格（唯一依據）

上半部是手寫約定，最下面的「API 一覽」由 `python tools/gen_interfaces.py` 從程式碼註解自動產生，請不要手動改。改了 method 簽名就重跑腳本並把結果一起 commit。

## 遊戲規則（簡易版）

- 沒有敵方角色。敵方城堡在畫面**左邊**（x = 32，不貼邊），我方主堡是**右邊**的一支旗子（`Castle.homeX()` = 464）。貓從旗子底下出生，往左走，進入射程後就停下來一直攻擊城堡。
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
9. **螢幕文字只能英文與數字**（`Output` 的內建字型）。原始碼註解用中文（UTF-8 存檔），只有要印在螢幕上的字串必須是英文。
10. **一個檔案一個 class**，檔名必須和 class 名稱相同，所有檔案放在同一個資料夾。
11. **沒有垃圾回收**：`new` 出來的東西要自己 `dispose()`。

## 修改介面的流程

1. 開 issue，標 `interface`，說明要改什麼、誰會受影響。
2. 三人都同意。
3. 同一個 PR 內改程式碼、重跑 `tools/gen_interfaces.py`、更新使用到的地方。

## API 一覽

<!-- BEGIN GENERATED -->

### Main

整個遊戲的進入點：WorldMap -> Battle -> ResultScreen 的迴圈。打贏一關會在地圖上開放下一關。 在地圖按 ESC 會顯示結束畫面再結束遊戲，讓程式看起來不像當掉。

| 種類 | 簽名 | 說明 |
|---|---|---|
| function | `void showEnding()` | 玩家在地圖離開時顯示的結束畫面：畫面中央一個有框的橫幅。 |

### WorldMap

關卡地圖畫面。邏輯：C。繪圖：B（Renderer.drawWorldMap，會自己清除畫面）。 levelCount() 個關卡一律都會顯示。一開始只開放第 1 關，打贏最新開放的那一關才開放下一關。 游標不能移到未開放的關卡：嘗試移過去會短暫顯示 "NOT UNLOCKED YET!"。

| 種類 | 簽名 | 說明 |
|---|---|---|
| function | `void init()` | 只開放第 1 關。程式開始時呼叫一次。 |
| function | `int levelCount()` | 遊戲的關卡總數，全部都顯示在地圖上。城堡每一關都會變強（Castle.hpFor）。 |
| function | `int unlockedCount()` | 已開放的關卡數（1 到 levelCount()）：玩家可以選第 1 關到第 unlockedCount() 關。 |
| function | `int noticeLoops()` | "NOT UNLOCKED YET!" 提示在畫面上停留的地圖迴圈次數（一次迴圈約 30 ms）。 |
| function | `void markCleared(int level)` | 打贏一場戰鬥後呼叫。打贏最新開放的關卡會開放下一關（最多到 levelCount()）。 |
| function | `int run()` | 顯示有全部關卡的地圖，游標從最新開放的關卡開始。LEFT 與 RIGHT 在已開放的關卡間切換 （往未開放的關卡按 RIGHT 會改成顯示提示），SPACE 開始該關，ESC 離開。 回傳選到的關卡（1 以上），玩家離開時回傳 -1。 |

### ResultScreen

戰鬥結束後的勝利／失敗畫面。負責：C（畫面中央的文字由 B 的 Anim class 印出）。

| 種類 | 簽名 | 說明 |
|---|---|---|
| function | `void run(int result)` | 顯示勝利（result = 1）或失敗（result = 0）畫面，然後等待 SPACE。玩家確認後返回。 |

### Battle

一場戰鬥：擁有遊戲主迴圈、單位池、城堡與金錢。負責：C。 規則：金錢每幀增加，最多到 maxMoney()；玩家用數字鍵或 LEFT/RIGHT 選貓，按 SPACE 出擊選中的貓 （錢要夠、冷卻要結束）；打倒左邊的敵方城堡就勝利，時間用完就失敗；P 開啟暫停選單 （Resume Game / Main Menu）。暫停時計時停止。

| 種類 | 簽名 | 說明 |
|---|---|---|
| function | `int WIN()` | 結果代碼：玩家勝利。 |
| function | `int LOSE()` | 結果代碼：玩家失敗。 |
| function | `int QUIT()` | 結果代碼：玩家回到主選單或按了 ESC。 |
| function | `int RUNNING()` | 內部標記，表示戰鬥還在進行。pause() 選「繼續」時也回傳這個值。 |
| function | `int frameMs()` | 每幀的毫秒數（傳給 Sys.wait）。 |
| function | `int moneyPerFrame()` | 每幀增加的金錢（2 大約是每秒 66）。 |
| function | `int noticeFrames()` | 場上已滿導致出擊失敗後，"CAT LIMIT REACHED!" 提示在畫面上停留的幀數。 |
| function | `int startMoney()` | 戰鬥開始時的金錢。 |
| function | `int timeLimit()` | 戰鬥時間限制（秒）。目前設得很大；調低可以讓遊戲變難。 |
| function | `int framesPerSecond()` | 算作時間限制一秒的幀數（約 1000 / frameMs()）。 |
| function | `int maxMoney()` | 金錢不會超過這個值（讓 HUD 保持 4 位數，也避免 16 位元整數溢位）。 |
| function | `int run(int level)` | 執行指定關卡（1 以上）的一整場戰鬥。回傳 WIN() = 1、LOSE() = 0（時間到）或 QUIT() = -1。 |
| function | `Array makePool(int n)` | 建立單位池：一個含 n 個不在場上的 Unit 的陣列。 |
| function | `Array makeCooldowns()` | 建立冷卻陣列：每種使用中的貓一個計數器，全部為 0（可以出擊）。 |
| function | `void disposePool(Array units, int n)` | 釋放單位池的前 n 個單位，再釋放單位池陣列本身。 |
| function | `int pause()` | 暫停戰鬥並在畫面中央顯示兩個選項的選單： 0 = Resume Game（回傳 RUNNING()） 1 = Main Menu  （回傳 QUIT()） UP/DOWN（或 LEFT/RIGHT）切換選項，SPACE/ENTER 確認，P 繼續遊戲，ESC 回到選單。 |
| function | `int trySpawnCat(Array units, int n, Array cooldowns, int money, int catType)` | 嘗試出擊一隻 catType 種類的貓（0 到 numCats() - 1）。這種貓還在冷卻、錢不夠付價格， 或單位池沒有空位時就失敗。成功時，這隻貓會出現在隨機一個空的深度層（見 pickDepth）， 冷卻開始計算並回傳價格（0 以上）；由呼叫者從金錢扣掉。 失敗時回傳 -1，什麼都不改變。 |
| function | `Unit freeUnit(Array units, int n)` | 回傳單位池裡第一個不在場上的單位；單位池滿了就回傳 null。 |
| function | `void tickCooldowns(Array cooldowns)` | 把每種貓的出擊冷卻減少一幀（到 0 為止）。 |
| function | `int random(int n)` | 回傳 0 到 n - 1 的偽隨機數（n 為 1 到 1009）。Jack 沒有亂數，所以這是一個小型的 線性同餘產生器，計算過程不會超出 16 位元：seed = (seed * 31 + 7) mod 1009。 |
| function | `int mod(int a, int b)` | a mod b，a 至少為 0、b 至少為 1。 |
| function | `int pickDepth(Array units, int n)` | 幫新出擊的貓選一個深度層（0 到 n - 1）：隨機選一個沒有在場單位使用的層，讓貓永遠不會 完全疊在一起。深度層數和單位池格數一樣多，所以有空格就一定有空的層。 |
| function | `boolean laneTaken(Array units, int n, int lane)` | 單位池前 n 個之中，有在場單位站在指定的深度層時為 true。 |

### Input

鍵盤輔助工具，偵測「按下瞬間」。負責：C。 按鍵碼：SPACE 32、ENTER 128、數字 1..5 是 49..53、P 80 或 p 112、 左 130、上 131、右 132、下 133、ESC 140。

| 種類 | 簽名 | 說明 |
|---|---|---|
| function | `void init()` | 重設按下瞬間的偵測。程式開始時呼叫一次。 |
| function | `int poll()` | 每幀呼叫一次。只在按鍵剛按下的那一幀回傳按鍵碼；按住不放之後回傳 0。 |
| function | `int spawnIndex(int key)` | 按鍵 1 到 5 回傳 0 到 4（要出擊的貓種類），其他按鍵回傳 -1。種類大於等於 UnitTable.numCats() 時 Battle 會忽略。 |
| function | `boolean isDeploy(int key)` | 戰鬥中按 SPACE 時為 true：出擊選中的貓。 |
| function | `boolean isPause(int key)` | 按 P 或 p 時為 true：暫停或繼續。 |
| function | `boolean isLeft(int key)` | 按左方向鍵時為 true。 |
| function | `boolean isUp(int key)` | 按上方向鍵時為 true（暫停選單移動用）。 |
| function | `boolean isRight(int key)` | 按右方向鍵時為 true。 |
| function | `boolean isDown(int key)` | 按下方向鍵時為 true（暫停選單移動用）。 |
| function | `boolean isConfirm(int key)` | 按 SPACE 時為 true（確認）。 |
| function | `boolean isEnter(int key)` | 按 ENTER 時為 true（選單中的另一種確認）。 |
| function | `boolean isEsc(int key)` | 按 ESC 時為 true（離開）。 |

### Unit

一隻出擊的貓。Unit 放在 Battle 建立的固定單位池裡，用 spawn() 重複使用；戰鬥中不要 new 或 dispose。 負責：A。數值來自 UnitTable；B 依 getType()、getState()、getFrame() 與 getX() 畫出單位。 貓在右邊我方旗子下出現，往左走向左邊的敵方城堡，並持續攻擊直到戰鬥結束。 貓沒有壽命：出擊後就一直留在場上。DYING 與 DEAD 保留給之後可能加入的死亡原因。 每隻貓還有一個深度（0 = 最前面一層，越大越後面），由 Battle 在出擊時決定；B 把越深的貓畫得越高。

| 種類 | 簽名 | 說明 |
|---|---|---|
| function | `int WALK()` | 狀態：走向城堡。 |
| function | `int ATTACK()` | 狀態：攻擊城堡（準備、命中或冷卻）。 |
| function | `int DYING()` | 狀態：播放離場動畫（目前沒有任何事會觸發）。持續 UnitTable.dyingFrames() 幀。 |
| function | `int DEAD()` | 狀態：結束，這個池格又空出來了。 |
| constructor | `Unit new()` | 建立一個不在場上的池格。 |
| method | `void spawn(int aType, int aDepth)` | 把這個池格（重新）設定成一隻新的 aType 種類的貓，置中在我方旗子（Castle.homeX()）下方、深度層 aDepth（0 = 最前面）：狀態 WALK，在場上。 |
| method | `boolean isActive()` | 這個池格裡有在場或正在離場的單位時為 true。 |
| method | `int getType()` | 貓的種類（0 到 numCats() - 1）。 |
| method | `int getX()` | 左邊緣的像素位置（0 到 511）。y 由 B 從 Renderer.groundY() 推算。 |
| method | `int getDepth()` | 出擊時給定的深度層：0 是最前面，越大越後面。只影響繪圖。 |
| method | `int getState()` | WALK、ATTACK、DYING、DEAD 其中之一。 |
| method | `int getFrame()` | 在目前狀態經過的幀數，給 B 選擇動畫幀用。 |
| method | `void update(Castle castle)` | 讓這個單位前進一幀。castle 是左邊的攻擊目標。 往左走到距離城堡右邊緣 UnitTable.range(type) 以內，然後每隔 UnitTable.attackInterval(type) 幀用 castle.takeDamage(UnitTable.attack(type)) 攻擊一次。 |
| method | `void dispose()` | 釋放這個物件。 |

### UnitTable

各種貓的數值表，以及全域上限。負責：A。 開始時呼叫一次 init()。數值與 docs/balance.md 一致。 貓的編號是 0 到 maxCatTypes() - 1。目前只使用前 numCats() 種；其餘是保留的列。 要新增一種貓：在 init() 填好它的那一列，再把 numCats() 加一。編號不會移動。 時間以幀計算，距離以像素計算，價格以金錢單位計算。

| 種類 | 簽名 | 說明 |
|---|---|---|
| function | `void init()` | 填好數值表。必須在其他讀取數值的 UnitTable 函式之前執行。 |
| function | `void set(int type, int cost, int cooldown, int speed, int attack, int range, int interval, int width)` | 寫入數值表的一列。只給 init() 使用。 |
| function | `int numCats()` | 目前使用中的貓種類：種類 0 到 numCats() - 1。新增一列時把它加大（最多到 maxCatTypes()）。 |
| function | `int maxCatTypes()` | 保留的貓種類容量（每個數值表的列數，對應數字鍵 1 到 5）。 |
| function | `int poolSize()` | 共用單位池的大小：畫面上同時最多幾隻貓。 |
| function | `int dyingFrames()` | 消失動畫持續的幀數（Unit 會維持 DYING 這麼久）。 |
| function | `int cost(int type)` | 出擊這種貓的價格（金錢單位）。 |
| function | `int cooldown(int type)` | 同一種貓再次出擊前要等的幀數。 |
| function | `int speed(int type)` | 每幀移動的像素數。 |
| function | `int attack(int type)` | 每次命中對城堡造成的傷害。 |
| function | `int range(int type)` | 攻擊距離（像素），從單位的前緣量到城堡。 |
| function | `int attackInterval(int type)` | 兩次命中之間的幀數。 |
| function | `int width(int type)` | 圖案與判定框的寬度（像素）。 |

### Castle

左邊的敵方城堡（離邊緣稍微往內）：貓唯一的攻擊目標。負責：A。 貓在右邊玩家的旗子下出現（homeX()），往左走到城堡後攻擊它。

| 種類 | 簽名 | 說明 |
|---|---|---|
| function | `int width()` | 城堡寬度（像素）。 |
| function | `int homeX()` | 右邊我方旗桿的 x（不在邊緣上）。貓置中在它下方出現。 |
| function | `int hpFor(int level)` | 某一關（1 以上）的城堡初始血量。 |
| constructor | `Castle new(int aMaxHp)` | 建立一座滿血的城堡。 |
| method | `int getX()` | 城堡左邊緣的像素位置（在戰場左側，離邊緣稍微往內）。 |
| method | `int getHp()` | 目前血量。 |
| method | `int getMaxHp()` | 初始血量。 |
| method | `void takeDamage(int dmg)` | 扣掉 dmg，最低為 0。 |
| method | `boolean isDestroyed()` | 血量降到 0 之後為 true。 |
| method | `void dispose()` | 釋放這個物件。 |

### Renderer

所有戰鬥畫面的繪圖，以細部的增量方式更新（上方列、戰場、下方貓咪卡片的版面）。負責：B。 規則：Battle 每一幀都會呼叫 drawUnits、drawHud、drawMoney、drawSelection 與 drawTimer，所以它們只重畫有變動的部分。 規則：不要在每幀都會執行的程式碼裡放字串常數（見 docs/interfaces.md 的 Jack 陷阱）。 規則：固定文字用 Renderer.say("...") 印出，它印完會釋放字串，所以不會洩漏記憶體。

| 種類 | 簽名 | 說明 |
|---|---|---|
| function | `void init()` | 配置每個池格與 HUD 的快取。程式開始時呼叫一次。 |
| function | `void say(String s)` | 在游標位置印出 s，然後釋放它。只能傳字串常數，例如 Renderer.say("Hi")： Jack 每次執行到字串常數都會建立新的 String 而且永遠不釋放，這個函式就是用來防止洩漏。 |
| function | `int groundY()` | 地面線的 y 像素。y = 191..255 留給下方的貓咪出擊列。 |
| function | `int roadTop()` | 路面後緣線的 y。路面是這條線與 groundY()（路面前緣）之間的帶狀區域：每個深度層的貓 腳都落在裡面，所以每隻貓都站在路上。 |
| function | `int roadMid()` | 路面中間的 y。敵方城堡與我方旗子立在這裡。 |
| function | `int laneStep()` | 單位每往後一個深度層就往上畫的像素數（第 0 層站在地面線上）。保持很小以呈現平視的角度，讓後面的貓看起來不會像站在前面的貓頭上。 |
| function | `int unitY(Unit u)` | 單位 u 圖案的上緣 y：站在地面線上，每個深度層再往上提高 laneStep()。 |
| function | `int laneShift()` | 單位每往後一個深度層就往右畫的像素數（只影響繪圖，不影響戰鬥）。 |
| function | `int unitX(Unit u)` | 單位 u 圖案的左緣 x：實際的 x 每個深度層再往右移 laneShift()，讓站在同一個位置的兩隻貓 都看得到。會限制在範圍內，圖案不會超出螢幕。 |
| function | `void drawBackground()` | 清除畫面、重設快取，並畫出上方列、地面線與下方的貓咪卡片。 |
| function | `void printCatName(int index)` | 印出第 index 格的貓咪名稱（在 drawBackground 時呼叫一次）。 |
| function | `void drawCastle(Castle c)` | 畫一次左邊的敵方城堡，並初始化城堡上方的血量文字與血條。 |
| function | `void drawCastleHpText(int hp, int maxHp)` | 只更新城堡血條上方的 "cur/max" 血量數字（第 8 列，緊接在 "HP:" 標籤後面）。 |
| function | `void drawCastleHpBar(Castle c)` | 只更新城堡屋頂上方的血條（y = 102..108），不重畫城堡。 |
| function | `void drawCooldownSlot(int index, int cd)` | 只更新一隻貓下方卡片裡的冷卻數字與充能條。 |
| function | `void drawMoney(int money, int maxMoney)` | 金錢改變時，只更新右上角的金錢顯示 "cur/max"（第 1 列，第 54 欄）。 |
| function | `void drawTimer(int seconds)` | 剩餘時間改變時，只更新上方中央的 "M:SS"（第 1 列，第 32 欄）。負數顯示 0:00。 |
| function | `void drawSelection(int selected)` | 只更新選中貓咪卡片的 '*' 標記與外框強調。 |
| function | `void drawPause(int selected)` | 在畫面中央畫出暫停視窗，有兩個選項：Resume Game（0）與 Main Menu（1）。 |
| function | `void updatePauseCursor(int selected)` | 只更新暫停視窗裡的 '>' 選擇箭頭（不使用字串常數）。 |
| function | `void clearPause()` | 擦掉畫面中央的暫停視窗，讓戰鬥繼續時不留殘影。被蓋住的單位由下一次 drawUnits 重畫； 提示被標成未知狀態，若仍在顯示，下一次 drawNotice 會重畫它。 |
| function | `void drawNotice(boolean show)` | 顯示（show = true）或隱藏畫面中間稍上方的 "CAT LIMIT REACHED!" 提示 （第 6 列，y = 66..76）。每幀呼叫；只在狀態改變時才畫。 |
| function | `void drawLockedNotice(boolean show)` | 顯示（show = true）或隱藏地圖上的 "NOT UNLOCKED YET!" 提示（第 7 列，y = 77..87， 在標題與關卡之間）。每次地圖迴圈都呼叫；只在狀態改變時才畫。drawWorldMap 會重設它。 |
| function | `int flagTop()` | 我方旗桿的上緣 y。旗子掛在最高的貓上方，所以貓只會穿過旗桿。 |
| function | `void drawHomeFlag()` | 在 Castle.homeX() 畫出我方旗子：一根立在路面中間的旗桿，右邊掛著方形旗幟。 貓從它下方出現。 |
| function | `void drawFlagPole()` | 只重畫立在路面中間、2 像素寬的旗桿（走過的單位會把它擦掉）。 |
| function | `void drawRectOutline(int x1, int y1, int x2, int y2)` | 輔助函式：用目前的 Screen 顏色畫 1 像素的矩形外框。 |
| function | `int computeBarFill(int cur, int max, int barWidth)` | 安全地計算填滿的像素寬度 [0..barWidth]，不會發生 16 位元整數溢位。 |
| function | `void drawUnits(Array units, int n)` | 擦掉上一幀為前 n 個池格畫的東西，再從最後面一層畫到最前面一層 （深度 n - 1 到 0）畫出每個在場單位，讓前面的貓蓋住後面的貓。 同時修補被擦掉的單位下方的路面後緣，並在前後層之間重畫我方旗桿。 |
| function | `void drawHud(Castle castle, Array cooldowns)` | 以增量方式只更新城堡上方的血量（文字與血條）以及有變動的貓咪冷卻格。 |
| function | `int numDigits(int value)` | 回傳 value 用 Output.printInt 印出時的字元數。 |
| function | `void printPaddedNum(int row, int col, int value, int width)` | 在 (row, col) 印出 value，用空白補到 width 個字元（不使用字串常數）。 |
| function | `void printRatio(int row, int col, int cur, int max, int totalWidth)` | 在 (row, col) 印出 "cur/max"，用空白補到 totalWidth 個字元（不使用字串常數）。 |
| function | `void drawWorldMap(int levelCount, int selected)` | 畫出關卡地圖：levelCount 個關卡標記，第 selected 個（1 以上）會被強調。 |

### Sprites

單位的圖案繪製。負責：B。 玩家的貓（種類 0-2）在右邊出現，面向左邊的敵方城堡。 敵方單位（種類 3-4）在左邊出現，面向右邊的玩家這一側。 所有座標都嚴格落在 [x, x + UnitTable.width(type) - 1] 與 [y, y + height(type) - 1] 之內。 貓用 2 像素的線條畫。每隻貓先把身體（與耳朵）填成白色，再畫線條，所以前面的貓會蓋住 後面那隻貓的線條。Renderer.drawUnits 因此從最後面一層畫到最前面一層。

| 種類 | 簽名 | 說明 |
|---|---|---|
| function | `int height(int type)` | 每種單位的圖案高度（像素）。 |
| function | `void draw(int type, int state, int frame, int x, int y)` | 以 (x, y) 為左上角，畫出 (type, state, frame) 對應的圖案。 |
| function | `void erase(int type, int x, int y)` | 清除以 (x, y) 為左上角的圖案原本佔用的區域。 |
| function | `void drawOutline(int x1, int y1, int x2, int y2)` | 輔助函式：從 (x1, y1) 到 (x2, y2) 畫 1 像素的黑色矩形外框。 |
| function | `void thickLine(int x1, int y1, int x2, int y2)` | 輔助函式：2 像素粗的線，也就是 (x1, y1) 到 (x2, y2) 的線，加上往下一個像素的同一條線。 |
| function | `void thickBox(int x1, int y1, int x2, int y2)` | 輔助函式：從 (x1, y1) 到 (x2, y2) 畫 2 像素粗的黑色矩形外框（x1 + 3 < x2，y1 + 3 < y2）。 |
| function | `void fillWhite(int bx1, int by1, int bx2, int by2, int lx1, int rx1, int earW, int earTop)` | 輔助函式：把身體矩形與兩個耳朵矩形填成白色，讓這個圖案蓋住後面單位在那裡畫的東西。 結束時顏色設回黑色，給接下來的線條使用。 |
| function | `void drawBasicCat(int x, int y, int w, int h, int state, int frame)` | 種類 0：基本貓，面向左（沒有尾巴；攻擊時張大嘴，沒有爪子）。設計尺寸 20 x 22 像素。 |
| function | `void drawTankCat(int x, int y, int w, int h, int state, int frame)` | 種類 1：坦克貓，面向左（高牆般的身體、平靜的臉、砸地攻擊）。設計尺寸 20 x 32 像素。 |
| function | `void drawAxeCat(int x, int y, int w, int h, int state, int frame)` | 種類 2：斧頭貓，面向左（頭盔帶、左手拿斧頭）。設計尺寸 20 x 24 像素。 |
| function | `void drawDoge(int x, int y, int w, int h, int state, int frame)` | 種類 3：敵方狗，面向右（尾巴在左，口鼻與咬在右）。 |
| function | `void drawHeavyEnemy(int x, int y, int w, int h, int state, int frame)` | 種類 4 以上：重型敵人，面向右（河馬般的笨重野獸，下顎朝右）。 |

### Anim

全螢幕畫面：戰鬥前的入場動畫（播完才返回），以及只有文字、沒有動畫的勝利與失敗畫面。負責：B。 單位的行走、攻擊與死亡動畫不在這裡：它們由 Sprites.draw 依狀態與幀數選擇。

| 種類 | 簽名 | 說明 |
|---|---|---|
| function | `void playIntro(int level)` | 戰鬥開始前的入場動畫。播完才返回。 |
| function | `void playWin()` | 勝利畫面：清除畫面，在正中央印出 "VICTORY!"，沒有動畫。立刻返回。 |
| function | `void playLose()` | 失敗畫面：清除畫面，在正中央印出 "DEFEAT..."，沒有動畫。立刻返回。 |

<!-- END GENERATED -->

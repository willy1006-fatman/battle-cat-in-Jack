# 貓咪大戰爭（Jack）

計算機概論期末專案：用 Jack 語言在 Hack 平台上做的貓咪大戰爭風格小遊戲。玩家用數字鍵選貓、空白鍵出擊（要花錢，每種有冷卻時間），貓咪從右邊走向左邊的敵方城堡並持續攻擊，在時限內打爆城堡就獲勝，時間到就失敗。

組員：A（戰鬥）、B（畫面與動畫）、C（流程與整合）。請把代號換成姓名。

## 資料夾

| 路徑 | 內容 |
|---|---|
| `src/` | 所有 `.jack` 原始碼（Jack 要求同資料夾，不能分子資料夾） |
| `tests/` | 每人一個單獨測試用的 `Main.jack` |
| `tools/` | 建置與文件產生腳本 |
| `docs/` | 介面規格、數值表、報告草稿 |
| `assets/sprites/` | 圖樣草稿 |
| `video/` | 影片分鏡（不要放影片檔） |

## 怎麼跑

1. 準備建置資料夾：
   - 整個遊戲：`./tools/run_test.sh game`（Windows：`python tools/run_test.py game`）
   - 單獨測試：`./tools/run_test.sh a-combat`（或 `b-render`、`c-flow`）
2. 用 nand2tetris 的 JackCompiler 編譯 `build/<名稱>/`。
3. 在 VM Emulator 載入同一個資料夾並執行。

## 分工

| 人 | 負責 | 檔案 |
|---|---|---|
| 張宇呈 | 貓咪數值、移動與攻擊、城堡血量 | `Unit` `UnitTable` `Castle` |
| 宋恩澤 | 繪圖、動畫、HUD、地圖與結算畫面 | `Renderer` `Sprites` `Anim` |
| 詹哲崴 | 主迴圈、畫面切換、輸入、冷卻與出擊、整合 | `Main` `Battle` `WorldMap` `ResultScreen` `Input` |

## 規則

- 介面以 `docs/interfaces.md` 為唯一依據，要改先開 issue 並全組同意。
- `main` 分支永遠能編譯並執行，用 pull request 合併。
- 原始碼註解用中文（UTF-8 存檔）。`/** */` 註解會自動產生 `docs/interfaces.md` 的 API 一覽。若你的電腦編譯失敗，請立刻告訴組員。
- 詳細約定與 Jack 的地雷見 `docs/interfaces.md`。

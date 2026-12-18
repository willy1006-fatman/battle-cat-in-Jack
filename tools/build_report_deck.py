"""Build docs/report/report.pptx from the report draft (chapters 1 and 2, skeleton for 3 to 6)."""
import copy
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn

import os
REPORT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "report")
IMG = os.path.join(REPORT, "img") + os.sep
OUT = os.path.join(REPORT, "report.pptx")
# Needs python-pptx: pip install python-pptx

DARK = RGBColor(0x1F, 0x24, 0x28)
INK = RGBColor(0x1F, 0x24, 0x28)
MUTED = RGBColor(0x5F, 0x66, 0x70)
ACCENT = RGBColor(0xE0, 0x7A, 0x1F)
TINT = RGBColor(0xF1, 0xF2, 0xF4)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
LINE = RGBColor(0xC9, 0xCD, 0xD2)
LATIN = "Calibri"
HEAD = "Cambria"
CJK = "Microsoft JhengHei"
MONO = "Courier New"

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
L_TITLE_ONLY = prs.slide_layouts[5]
L_BLANK = prs.slide_layouts[6]
W = 13.333


def style_run(run, size, bold=False, color=INK, font=LATIN, italic=False):
    f = run.font
    f.size = Pt(size)
    f.bold = bold
    f.italic = italic
    f.color.rgb = color
    f.name = font
    rpr = run._r.get_or_add_rPr()
    for tag in ("a:ea", "a:cs"):
        old = rpr.find(qn(tag))
        if old is not None:
            rpr.remove(old)
    ea = rpr.makeelement(qn("a:ea"), {"typeface": CJK})
    # a:ea must follow a:latin
    latin = rpr.find(qn("a:latin"))
    if latin is not None:
        latin.addnext(ea)
    else:
        rpr.append(ea)


def add_runs(par, parts, size, color=INK, font=LATIN):
    """parts: list of str or (text, dict(bold/mono/color/italic))."""
    for p in parts:
        if isinstance(p, str):
            p = (p, {})
        text, o = p
        r = par.add_run()
        r.text = text
        style_run(r, o.get("size", size), o.get("bold", False), o.get("color", color),
                  MONO if o.get("mono") else font, o.get("italic", False))


def textbox(slide, x, y, w, h, paras, size=16, color=INK, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
            font=LATIN, bullets=False, space_after=6, name=None, line_spacing=None):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = Inches(0.03)
    for i, parts in enumerate(paras):
        par = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        par.alignment = align
        par.space_after = Pt(space_after)
        if line_spacing:
            par.line_spacing = line_spacing
        if isinstance(parts, str):
            parts = [parts]
        add_runs(par, parts, size, color, font)
        if bullets:
            pPr = par._p.get_or_add_pPr()
            pPr.set("marL", str(Inches(0.28)))
            pPr.set("indent", str(-Inches(0.22)))
            bu = pPr.makeelement(qn("a:buChar"), {"char": "•"})
            buf = pPr.makeelement(qn("a:buFont"), {"typeface": "Arial"})
            pPr.append(buf)
            pPr.append(bu)
    return tb


def rect(slide, x, y, w, h, fill=TINT, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, name=None, radius=0.08):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        s.name = name
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(1.5)
    s.shadow.inherit = False
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = radius
    s.text_frame.text = ""
    return s


def shape_text(s, paras, size=14, color=INK, align=PP_ALIGN.CENTER, bold=False):
    tf = s.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = Inches(0.08)
    for i, parts in enumerate(paras):
        par = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        par.alignment = align
        if isinstance(parts, str):
            parts = [(parts, {"bold": bold})]
        add_runs(par, parts, size, color)


def arrow(slide, x1, y1, x2, y2, color=INK):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = color
    c.line.width = Pt(2)
    ln = c.line._get_or_add_ln()
    tail = ln.makeelement(qn("a:tailEnd"), {"type": "triangle", "w": "med", "len": "med"})
    ln.append(tail)
    return c


def picture(slide, file, x, y, w, name=None, alt=""):
    p = slide.shapes.add_picture(IMG + file, Inches(x), Inches(y), Inches(w))
    p.line.color.rgb = INK
    p.line.width = Pt(1)
    if name:
        p.name = name
    if alt:
        p._element.nvPicPr.cNvPr.set("descr", alt)
    return p


def tag(slide, x, y, text, dark=False):
    s = rect(slide, x, y, 1.55, 0.34, fill=(DARK if not dark else WHITE), radius=0.5)
    shape_text(s, [[(text, {"bold": True})]], size=11, color=(WHITE if not dark else DARK))
    return s


def content_slide(title, tag_text=None, notes=None):
    s = prs.slides.add_slide(L_TITLE_ONLY)
    t = s.shapes.title
    t.left, t.top, t.width, t.height = Inches(0.6), Inches(0.35), Inches(10.6), Inches(0.9)
    tf = t.text_frame
    tf.text = ""
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = 0
    par = tf.paragraphs[0]
    par.alignment = PP_ALIGN.LEFT
    add_runs(par, [(title, {"bold": True})], 32, INK, LATIN)
    if tag_text:
        tag(s, W - 0.6 - 1.55, 0.63, tag_text)
    if notes:
        s.notes_slide.notes_text_frame.text = notes
    return s


def dark_slide(notes=None):
    s = prs.slides.add_slide(L_BLANK)
    bg = s.background.fill
    bg.solid()
    bg.fore_color.rgb = DARK
    if notes:
        s.notes_slide.notes_text_frame.text = notes
    return s


def divider(num, title, sub, tag_text):
    s = dark_slide()
    textbox(s, 0.9, 2.2, 3.0, 1.6, [[(num, {"bold": True})]], size=96, color=ACCENT, font=HEAD)
    textbox(s, 3.4, 2.45, 9.0, 0.9, [[(title, {"bold": True})]], size=40, color=WHITE, font=LATIN)
    textbox(s, 3.4, 3.4, 9.0, 1.2, [sub], size=18, color=RGBColor(0xC9, 0xCD, 0xD2))
    tag(s, 3.45, 4.6, tag_text, dark=True)
    return s


DRAFT_NOTES = ("草稿註記（定稿前處理）：\n"
               "1. 專案名稱、團隊名稱還沒決定，暫用「（專案名稱待定）」。截圖上的 BATTLE CATS 與貓名來自現有的商業遊戲，建議改成自己的名稱後重拍截圖。\n"
               "2. 第 1、2 章是 C 的草稿；第 3 章（A）、第 4 章（B）、第 5、6 章（三人）還沒寫。\n"
               "3. 課程規定報告不能放原始碼連結，請不要貼 GitHub 網址。\n"
               "4. 課程要求報告是 HTML 或 PDF：定稿後用 PowerPoint「另存為 PDF」繳交。")

# ---------- 1. Title ----------
s = dark_slide(DRAFT_NOTES)
textbox(s, 0.8, 1.1, 6.2, 0.5, [[("Introduction to Computer · Fall 2026 · 期末專案報告", {})]], size=16,
        color=RGBColor(0xC9, 0xCD, 0xD2))
textbox(s, 0.8, 1.7, 6.4, 2.0, [[("（專案名稱待定）", {"bold": True})]], size=44, color=WHITE, font=LATIN)
textbox(s, 0.8, 3.15, 6.4, 1.0, [["用 Jack 語言在 Hack 平台上打造的"], [("貓咪攻城遊戲", {"color": ACCENT, "bold": True})]],
        size=22, color=WHITE, space_after=2)
textbox(s, 0.8, 4.9, 6.2, 1.3, [[("團隊：", {"bold": True}), "（團隊名稱待定）"],
                                [("組員：", {"bold": True}), "張宇呈、宋恩澤、詹哲崴"]],
        size=18, color=WHITE, space_after=8)
picture(s, "battle.png", 7.35, 2.0, 5.3, alt="遊戲戰鬥畫面")

# ---------- 2. Contents ----------
s = content_slide("報告內容")
rows = [("1", "專案簡介", "玩法、操作、數值、畫面、如何試玩", "Implemented", "C"),
        ("2", "系統架構", "class 分工、畫面流程、每幀流程、物件池", "Implemented", "C"),
        ("3", "戰鬥與數值", "資料表驅動的單位設計、移動與攻擊規則", "Implemented", "A"),
        ("4", "畫面與動畫", "局部重畫、遮擋、動畫幀", "Implemented", "B"),
        ("5", "Jack 與 Hack 的限制", "遇到的限制與解法", "Learned", "三人"),
        ("6", "調查、心得與分工", "向 AI 與資料調查的內容、心得", "Surveyed · Learned", "三人")]
y = 1.55
for num, title, sub, kind, owner in rows:
    rect(s, 0.6, y, 12.13, 0.78, fill=TINT, radius=0.15)
    c = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(0.8), Inches(y + 0.12), Inches(0.54), Inches(0.54))
    c.fill.solid(); c.fill.fore_color.rgb = ACCENT; c.line.fill.background(); c.shadow.inherit = False
    shape_text(c, [[(num, {"bold": True})]], size=16, color=WHITE)
    textbox(s, 1.55, y + 0.1, 3.4, 0.6, [[(title, {"bold": True})]], size=18, anchor=MSO_ANCHOR.MIDDLE)
    textbox(s, 4.95, y + 0.1, 4.9, 0.6, [sub], size=15, color=MUTED, anchor=MSO_ANCHOR.MIDDLE)
    textbox(s, 9.85, y + 0.1, 2.0, 0.6, [kind], size=13, color=INK, anchor=MSO_ANCHOR.MIDDLE)
    textbox(s, 11.85, y + 0.1, 0.8, 0.6, [[(owner, {"bold": True})]], size=14, anchor=MSO_ANCHOR.MIDDLE)
    y += 0.9

# ---------- Chapter 1 ----------
divider("1", "專案簡介", "玩法、操作、數值、遊戲畫面與試玩方式", "Implemented")

s = content_slide("遊戲玩法：派出貓咪，在時間內打倒城堡", "Implemented")
picture(s, "battle.png", 0.6, 1.55, 6.4, alt="戰鬥畫面")
textbox(s, 0.6, 4.85, 6.4, 1.6,
        [["上方：暫停按鈕、剩餘時間、金錢。左邊是敵方城堡與血量，右邊是我方旗子，貓咪從旗子下出生。"
          "下方是貓咪卡片（價格、冷卻），選中的卡片有 * 與粗框。"]], size=13, color=MUTED)
cards = [("勝利", "城堡血量歸零"),
         ("失敗", "時間用完，城堡仍未倒下"),
         ("場上上限", "同時最多 4 隻貓；滿了再出擊會顯示 CAT LIMIT REACHED!"),
         ("關卡解鎖", "5 關一開始都看得到，只開放第 1 關；打贏最新一關才開放下一關")]
y = 1.55
for head, body in cards:
    rect(s, 7.4, y, 5.33, 1.12, fill=TINT, radius=0.12)
    textbox(s, 7.65, y + 0.13, 4.9, 0.4, [[(head, {"bold": True, "color": ACCENT})]], size=17)
    textbox(s, 7.65, y + 0.52, 4.9, 0.55, [body], size=14)
    y += 1.27

s = content_slide("操作方式", "Implemented")
data = [("畫面", "按鍵", "功能"),
        ("關卡地圖", "← →", "在已開放的關卡間移動；往未開放的關卡會顯示 NOT UNLOCKED YET!"),
        ("", "SPACE", "開始選中的關卡"),
        ("", "ESC", "結束遊戲（顯示結束畫面）"),
        ("戰鬥", "1 到 5，或 ← →", "選擇要出擊的貓咪（目前有 2 種）"),
        ("", "SPACE", "出擊（錢要夠、冷卻要結束、場上要有空位）"),
        ("", "P", "暫停選單：Resume Game／Main Menu（↑ ↓ 選擇，SPACE 或 ENTER 確認）"),
        ("", "ESC", "放棄這一關，回到地圖"),
        ("勝利／失敗", "SPACE", "回到地圖")]
tbl = s.shapes.add_table(len(data), 3, Inches(0.6), Inches(1.55), Inches(12.13), Inches(5.2)).table
tbl.columns[0].width = Inches(2.2)
tbl.columns[1].width = Inches(2.6)
tbl.columns[2].width = Inches(7.33)
for r, row in enumerate(data):
    for c, val in enumerate(row):
        cell = tbl.cell(r, c)
        cell.fill.solid()
        cell.fill.fore_color.rgb = DARK if r == 0 else (TINT if r % 2 == 0 else WHITE)
        tf = cell.text_frame
        tf.text = ""
        cell.margin_left = Inches(0.12)
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        add_runs(tf.paragraphs[0], [(val, {"bold": r == 0 or c == 0})], 15, WHITE if r == 0 else INK)

s = content_slide("遊戲數值", "Implemented", "數值的設計理由與攻擊規則由第 3 章（A）說明。時間限制是暫定值，定稿前依實測調整。")
data = [("貓咪", "價格", "冷卻（幀）", "速度（像素／幀）", "攻擊力", "射程", "攻擊間隔（幀）"),
        ("1：基本貓", "100", "45", "3", "10", "8", "20"),
        ("2：重擊貓", "250", "90", "2", "30", "24", "35")]
tbl = s.shapes.add_table(3, 7, Inches(0.6), Inches(1.55), Inches(12.13), Inches(1.5)).table
for r, row in enumerate(data):
    for c, val in enumerate(row):
        cell = tbl.cell(r, c)
        cell.fill.solid()
        cell.fill.fore_color.rgb = DARK if r == 0 else (TINT if r == 2 else WHITE)
        tf = cell.text_frame
        tf.text = ""
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        tf.paragraphs[0].alignment = PP_ALIGN.LEFT if c == 0 else PP_ALIGN.CENTER
        add_runs(tf.paragraphs[0], [(val, {"bold": r == 0 or c == 0})], 15, WHITE if r == 0 else INK)
stats = [("+2", "每幀增加的金錢", "開場 0，上限 9999"),
         ("300+200n", "第 n 關的城堡血量", "第 1 關 500，第 5 關 1300"),
         ("900 秒", "時間限制（暫定）", "暫停時計時停止"),
         ("30 ms", "每幀等待", "實際速度取決於模擬器")]
x = 0.6
for big, label, sub in stats:
    rect(s, x, 3.55, 2.86, 2.9, fill=TINT, radius=0.1)
    textbox(s, x + 0.2, 3.8, 2.5, 1.0, [[(big, {"bold": True})]], size=34, color=ACCENT, font=HEAD)
    textbox(s, x + 0.2, 4.85, 2.5, 0.5, [[(label, {"bold": True})]], size=16)
    textbox(s, x + 0.2, 5.4, 2.5, 0.8, [sub], size=13, color=MUTED)
    x += 3.09

def gallery(title, items, notes=None):
    s = content_slide(title, "Implemented", notes)
    pos = [(0.6, 1.5), (6.87, 1.5), (0.6, 4.4), (6.87, 4.4)]
    for (file, cap), (x, y) in zip(items, pos):
        picture(s, file, x + 0.53, y, 4.8, alt=cap)
        textbox(s, x, y + 2.45, 5.86, 0.4, [cap], size=12, color=MUTED, align=PP_ALIGN.CENTER)
    return s

gallery("遊戲畫面：地圖與戰鬥中", [
    ("map.png", "關卡地圖：一開始就顯示 5 關，只開放第 1 關"),
    ("map-locked.png", "往未開放的關卡移動時的提示"),
    ("pause.png", "暫停選單（時間停止）"),
    ("cat-limit.png", "場上已有 4 隻貓時再出擊的提示")],
    "截圖是從 VM Emulator 的螢幕記憶體自動匯出的（2 倍放大）。出擊上限那張剛好拍到重畫到一半，貓少畫了幾隻，定稿前可重拍。")
gallery("遊戲畫面：勝負與結束", [
    ("victory.png", "勝利：城堡崩塌動畫"),
    ("defeat.png", "失敗：我方旗子落下動畫"),
    ("map-stage2.png", "打贏第 1 關後開放第 2 關，游標自動移過去"),
    ("ending.png", "在地圖按 ESC 的結束畫面")])

s = content_slide("如何試玩", "Implemented", "草稿：定稿前請用實際要繳交的檔案，在網頁版與 Java 版各走一次，確認步驟與選單名稱正確。")
steps = [("開啟模擬器", "nand2tetris 的 VM Emulator（官方網頁版 IDE 或課程提供的 Java 版）"),
         ("載入資料夾", "載入 doc.zip 內整個 .vm 資料夾，不是單一檔案"),
         ("調整設定", "關閉動畫（Java 版選 No animation），速度調到最快，按執行"),
         ("開始操作", "先用滑鼠點一下模擬器的螢幕或鍵盤區，再依操作方式遊玩")]
x = 0.6
for i, (head, body) in enumerate(steps):
    rect(s, x, 2.3, 2.78, 3.1, fill=TINT, radius=0.08)
    c = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x + 0.25), Inches(2.55), Inches(0.7), Inches(0.7))
    c.fill.solid(); c.fill.fore_color.rgb = ACCENT; c.line.fill.background(); c.shadow.inherit = False
    shape_text(c, [[(str(i + 1), {"bold": True})]], size=20, color=WHITE)
    textbox(s, x + 0.25, 3.45, 2.35, 0.5, [[(head, {"bold": True})]], size=18)
    textbox(s, x + 0.25, 4.0, 2.35, 1.3, [body], size=14, color=INK)
    if i < 3:
        arrow(s, x + 2.82, 3.85, x + 3.05, 3.85, color=MUTED)
    x += 3.12

# ---------- Chapter 2 ----------
divider("2", "系統架構", "class 分工、畫面流程、每幀流程、物件池與測試方式", "Implemented")

s = content_slide("class 分工：一個 class 一個責任", "Implemented",
                  "Jack 沒有繼承也沒有模組系統，所以用 class 切分責任並分配給三位組員。三人只透過公開函式溝通，函式簽名寫在共同的介面文件裡，修改要三人同意。")
cols = [("張宇呈（A）", "戰鬥邏輯", [("UnitTable", "貓咪數值資料表與全域上限"),
                                  ("Unit", "一隻貓：狀態、位置、深度、移動與攻擊"),
                                  ("Castle", "城堡血量與位置；我方旗子位置")]),
        ("宋恩澤（B）", "畫面", [("Renderer", "戰鬥畫面、HUD、選單、提示、地圖；只重畫變動部分"),
                              ("Sprites", "每種貓在各狀態、各動畫幀的圖案"),
                              ("Anim", "入場、勝利、失敗三段全螢幕動畫")]),
        ("詹哲崴（C）", "流程與整合", [("Main", "進入點：串起地圖、戰鬥、結果與結束畫面"),
                                  ("WorldMap", "關卡地圖操作與解鎖狀態"),
                                  ("Battle", "戰鬥主迴圈：輸入、金錢、冷卻、出擊、暫停、勝負、計時"),
                                  ("ResultScreen", "勝負動畫後等待 SPACE"),
                                  ("Input", "鍵盤讀取與「按下瞬間」偵測")])]
x = 0.6
for who, role, items in cols:
    rect(s, x, 1.55, 3.9, 5.35, fill=TINT, radius=0.06)
    textbox(s, x + 0.25, 1.7, 3.4, 0.45, [[(who, {"bold": True})]], size=19)
    textbox(s, x + 0.25, 2.15, 3.4, 0.4, [[(role, {"color": ACCENT, "bold": True})]], size=14)
    yy = 2.7
    for cls, desc in items:
        textbox(s, x + 0.25, yy, 3.45, 0.85, [[(cls, {"mono": True, "bold": True})], [desc]], size=13, space_after=1)
        yy += 0.8
    x += 4.12

s = content_slide("呼叫方向固定，分頭開發也不打架", "Implemented")
boxes = {"C": (0.9, 3.0, "C：Battle", "主迴圈，呼叫 A 與 B"),
         "A": (6.0, 1.65, "A：Unit／Castle／UnitTable", "遊戲狀態與規則"),
         "B": (6.0, 4.35, "B：Renderer／Sprites／Anim", "只讀狀態，負責畫面")}
for k, (bx, by, head, body) in boxes.items():
    r = rect(s, bx, by, 4.3, 1.45, fill=(DARK if k == "C" else TINT), radius=0.12)
    shape_text(r, [[(head, {"bold": True})], [body]], size=16, color=(WHITE if k == "C" else INK))
arrow(s, 5.2, 3.45, 5.95, 2.45)
arrow(s, 5.2, 4.0, 5.95, 5.0)
arrow(s, 8.15, 4.3, 8.15, 3.15, color=MUTED)
textbox(s, 8.3, 3.5, 2.2, 0.5, [[("讀取 getter", {"italic": True})]], size=13, color=MUTED)
textbox(s, 10.6, 1.65, 2.2, 4.2, [["C 呼叫 A 與 B"], ["A 不呼叫 B"], ["B 只讀 A 的狀態，不改變遊戲狀態"]],
        size=15, bullets=True, space_after=10)

s = content_slide("畫面流程", "Implemented",
                  "Main.main() 是一個迴圈：WorldMap.run() 回傳關卡（ESC 回傳 -1 並結束），Battle.run(level) 回傳勝 1、敗 0、中途離開 -1。"
                  "打贏時呼叫 WorldMap.markCleared(level) 開放下一關；不是中途離開才顯示 ResultScreen。開放進度存在 WorldMap 的 static 變數裡。")
nodes = [(0.6, "Main", "初始化"), (3.75, "WorldMap", "選關卡"), (6.9, "Battle.run", "一場戰鬥"), (10.05, "ResultScreen", "勝利／失敗")]
for nx, head, sub in nodes:
    r = rect(s, nx, 2.9, 2.68, 1.2, fill=(DARK if head == "Battle.run" else TINT), radius=0.15)
    shape_text(r, [[(head, {"bold": True})], [(sub, {"size": 13})]], size=17, color=(WHITE if head == "Battle.run" else INK))
arrow(s, 3.28, 3.5, 3.75, 3.5)
arrow(s, 6.43, 3.35, 6.9, 3.35)
arrow(s, 9.58, 3.35, 10.05, 3.35)
textbox(s, 5.55, 2.45, 1.4, 0.4, ["SPACE 開始"], size=13, color=MUTED, align=PP_ALIGN.RIGHT)
textbox(s, 9.15, 2.45, 1.5, 0.4, ["贏或輸"], size=13, color=MUTED)
# back arrows drawn as elbow paths
r = rect(s, 4.5, 1.65, 7.2, 0.5, fill=WHITE, line=None)
shape_text(r, [[("SPACE 回地圖（打贏就開放下一關）", {})]], size=13, color=MUTED)
arrow(s, 11.39, 2.9, 11.39, 2.2, color=MUTED)
arrow(s, 5.09, 2.2, 5.09, 2.88, color=MUTED)
ln = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(5.09), Inches(2.2), Inches(11.39), Inches(2.2))
ln.line.color.rgb = MUTED; ln.line.width = Pt(2)
arrow(s, 7.6, 4.12, 6.45, 4.12 + 0.0, color=MUTED)
textbox(s, 6.55, 4.25, 4.2, 0.4, ["ESC 或暫停選單 Main Menu：回地圖"], size=13, color=MUTED)
arrow(s, 5.09, 4.12, 5.09, 5.35)
r = rect(s, 3.75, 5.38, 2.68, 1.0, fill=TINT, radius=0.15)
shape_text(r, [[("結束畫面", {"bold": True})], [("THANKS FOR PLAYING!", {"size": 12})]], size=16)
textbox(s, 5.2, 4.75, 1.0, 0.4, ["ESC"], size=13, color=MUTED)

s = content_slide("每幀流程：Battle.run 的一次迴圈", "Implemented",
                  "Input.poll() 只在按鍵剛按下的那一幀回傳按鍵碼，按住不放之後回傳 0，所以按住 SPACE 不會連續出擊。"
                  "暫停是另一個小迴圈，結束後回到主迴圈，期間時間與金錢都不變。先判斷勝利再判斷時間，所以最後一幀打倒城堡仍算勝利。")
steps = [("讀鍵", "Input.poll()\nESC 離開\nP 暫停"),
         ("選貓與出擊", "trySpawnCat 檢查冷卻、金錢、空位"),
         ("經濟", "金錢 +2，冷卻 −1"),
         ("單位邏輯", "每隻貓呼叫 Unit.update"),
         ("繪圖", "只重畫有變動的部分"),
         ("勝負", "城堡歸零勝；時間歸零敗"),
         ("等待", "Sys.wait(30)")]
x = 0.6
for i, (head, body) in enumerate(steps):
    r = rect(s, x, 1.9, 1.6, 3.3, fill=(ACCENT if i == 4 else TINT), radius=0.1)
    textbox(s, x + 0.12, 2.05, 1.36, 0.6, [[(str(i + 1), {"bold": True})]], size=26,
            color=(WHITE if i == 4 else ACCENT), font=HEAD)
    textbox(s, x + 0.12, 2.75, 1.36, 0.5, [[(head, {"bold": True})]], size=15, color=(WHITE if i == 4 else INK))
    textbox(s, x + 0.12, 3.3, 1.36, 1.85, body.split("\n"), size=13, color=(WHITE if i == 4 else INK))
    x += 1.75
textbox(s, 0.6, 5.55, 12.1, 0.8, [["一次迴圈就是一幀。第 5 步的繪圖函式（drawUnits、drawHud、drawMoney、drawSelection、drawTimer、drawNotice）"
                                   "都只在數值改變時才重畫，見「局部重畫」。"]], size=15, color=MUTED)

s = content_slide("物件池：戰鬥中不建立也不釋放物件", "Implemented")
textbox(s, 0.6, 1.6, 6.3, 4.8,
        [["Jack 沒有垃圾回收，new 出來的物件要自己 dispose()；頻繁配置也會讓 heap 零碎。"],
         ["戰鬥開始時 makePool(4) 一次建立 4 個 Unit，全部不在場上"],
         ["出擊時 freeUnit() 找出空的 Unit，用 spawn(type, depth) 重新設定"],
         ["戰鬥中完全不 new、不 dispose Unit；結束時 disposePool() 一次釋放"],
         ["池的大小就是場上上限，「場上已滿」等於「池裡沒有空位」"]],
        size=16, bullets=True, space_after=12)
labels = [("Unit 0", True), ("Unit 1", True), ("Unit 2", True), ("Unit 3", False)]
yy = 1.7
for lab, active in labels:
    r = rect(s, 7.6, yy, 2.2, 0.95, fill=(DARK if active else WHITE), line=(None if active else INK), radius=0.12)
    shape_text(r, [[(lab, {"bold": True})]], size=16, color=(WHITE if active else INK))
    textbox(s, 10.0, yy + 0.22, 2.8, 0.5, ["在場上" if active else "空位：下一隻從這裡出擊"], size=14,
            color=(INK if active else ACCENT))
    yy += 1.15

s = content_slide("局部重畫：只畫有變動的地方", "Implemented", "細節與做法由第 4 章（B）說明。")
textbox(s, 0.6, 1.6, 6.0, 4.6,
        [["Hack 的螢幕是記憶體映射的點陣，清掉整個畫面再重畫非常慢，也會閃爍。"],
         ["約定：每幀都會呼叫的繪圖函式，只在數值改變時才重畫對應的小區域。"],
         ["Renderer 記住上一幀畫過的金錢、秒數、冷卻與城堡血量，沒變就直接返回。"],
         ["城堡被攻擊時只更新血量文字與血條，不重畫城堡本體。"]],
        size=16, bullets=True, space_after=12)
picture(s, "battle.png", 7.0, 1.7, 5.7, alt="戰鬥畫面")
for (cx, cy, w, h) in [(7.0, 1.78, 5.7, 0.24), (7.33, 2.66, 1.12, 0.3), (7.14, 3.86, 2.18, 0.6)]:
    hl = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(cx), Inches(cy), Inches(w), Inches(h))
    hl.fill.background(); hl.line.color.rgb = ACCENT; hl.line.width = Pt(2.5); hl.shadow.inherit = False
textbox(s, 7.0, 4.75, 5.7, 0.8, [["橘框：每幀可能更新的區域（上方數字、城堡血量、冷卻條）。其他部分只在開場畫一次。"]],
        size=12, color=MUTED)

s = content_slide("深度與隨機：讓重疊的貓都看得到", "Implemented")
textbox(s, 0.6, 1.6, 6.3, 4.8,
        [["同一種貓會停在同一個位置而完全重疊，看起來像只有一隻。"],
         ["每隻貓有「深度」0 到 3：越深畫得越高、越右，並從後往前畫，讓前面的貓遮住後面的。深度只影響畫面，不影響攻擊。"],
         ["出擊時 pickDepth() 從「沒有貓的深度」中隨機挑一層，保證不會兩隻貓同一層。"],
         ["Jack 沒有內建亂數，所以自己寫線性同餘產生器；主迴圈每幀呼叫一次，結果取決於玩家按鍵的時機。"]],
        size=16, bullets=True, space_after=12)
rect(s, 7.4, 1.7, 5.33, 4.0, fill=TINT, radius=0.06)
textbox(s, 7.7, 1.95, 4.8, 0.5, [[("亂數公式", {"bold": True})]], size=16)
textbox(s, 7.7, 2.5, 4.8, 0.7, [[("seed = (seed × 31 + 7) mod 1009", {"mono": True, "bold": True})]], size=16)
textbox(s, 7.7, 3.4, 4.8, 0.5, [[("中間值最大", {"bold": True})]], size=16)
textbox(s, 7.7, 3.9, 4.8, 1.0, [[("31255", {"bold": True})]], size=48, color=ACCENT, font=HEAD)
textbox(s, 7.7, 4.95, 4.8, 1.2, [["1008 × 31 + 7 = 31255，小於 16 位元整數上限 32767，不會溢位。"]], size=14, color=MUTED)

s = content_slide("介面約定與測試", "Implemented",
                  "草稿：我們後來也用官方 VM Emulator 的測試腳本，直接寫入鍵盤記憶體 RAM[24576] 模擬按鍵，並把螢幕記憶體匯出成圖片檢查畫面（報告的截圖就是這樣產生的）。"
                  "這套方法是向 AI 諮詢後由 AI 建立的，請在第 6 章如實說明。")
cards = [("介面文件", "docs/interfaces.md 是三人之間的唯一依據：上半部手寫規則，下半部 API 一覽由腳本從程式碼註解自動產生，避免文件與程式不同步。"),
         ("各自的測試程式", "每人一個測試用 Main.jack（a-combat、b-render、c-flow），建置腳本換掉正式的 Main.jack。c-flow 檢查出擊規則與關卡解鎖，畫面上印出實際值與預期值對照。"),
         ("版本控制", "用 GitHub 協作；修改介面時，同時更新使用到的程式、測試與文件。")]
x = 0.6
for head, body in cards:
    rect(s, x, 1.9, 3.9, 3.9, fill=TINT, radius=0.06)
    textbox(s, x + 0.3, 2.15, 3.3, 0.5, [[(head, {"bold": True, "color": ACCENT})]], size=20)
    textbox(s, x + 0.3, 2.8, 3.3, 2.9, [body], size=16, line_spacing=1.15)
    x += 4.12

# ---------- Chapters 3 to 6 ----------
s = content_slide("第 3 到 6 章：待撰寫", None, "這一頁是給組員的分工提示，定稿時換成各章內容。")
todo = [("3", "戰鬥與數值", "A", "Implemented", "資料表驅動的單位設計、移動與攻擊規則、射程與停止位置、城堡血量公式、數值的設計理由"),
        ("4", "畫面與動畫", "B", "Implemented", "只更新變動區塊、先擦後畫、白色填底的遮擋、深度的畫法、動畫幀與三段全螢幕動畫"),
        ("5", "Jack 與 Hack 的限制", "三人", "Learned", "字串常數洩漏與 Renderer.say()、16 位元溢位、沒有 else if 與運算優先順序、沒有垃圾回收、座標越界當機"),
        ("6", "調查、心得與分工", "三人", "Surveyed · Learned", "如實寫出向 AI 諮詢的內容：問了什麼、AI 建議什麼、採用與修改了哪些、哪些是組員自己實作與驗證的")]
pos = [(0.6, 1.55), (6.83, 1.55), (0.6, 4.25), (6.83, 4.25)]
for (num, title, owner, kind, body), (x, y) in zip(todo, pos):
    rect(s, x, y, 5.9, 2.5, fill=TINT, radius=0.06)
    textbox(s, x + 0.3, y + 0.2, 0.8, 0.7, [[(num, {"bold": True})]], size=32, color=ACCENT, font=HEAD)
    textbox(s, x + 1.0, y + 0.25, 3.3, 0.5, [[(title, {"bold": True})]], size=18)
    textbox(s, x + 1.0, y + 0.7, 4.6, 0.4, [[("負責：" + owner + "　·　" + kind, {"color": MUTED})]], size=13)
    textbox(s, x + 0.3, y + 1.2, 5.3, 1.25, [body], size=14)

prs.core_properties.title = "（專案名稱待定）期末專案報告"
prs.core_properties.author = "張宇呈、宋恩澤、詹哲崴"
prs.save(OUT)
print("saved", OUT, len(prs.slides), "slides")

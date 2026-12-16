# 名片印刷檔產生器

用一份人員清單，一次產出整間公司的名片印刷檔：正面全公司共用、背面每人一張。

![預覽](preview.jpg)

- 成品 90×54 mm，四邊出血 3 mm，PDF 已設好 TrimBox，可直接送印刷廠
- 文字全部轉成外框（向量路徑），印刷廠不需要字型
- 正面是向量漸層光暈＋白色格線＋點狀顆粒，顏色、位置都寫在設定檔裡
- 另外輸出 SVG，可以用 Illustrator 再修改

## 需要

- macOS（字型直接讀系統內建的蘋方、Futura、Avenir）
  - 蘋方要先在「字體簿」搜尋 **PingFang TC** 並下載
- Google Chrome（把 SVG 轉成 PDF）
- Python 3，套件：`pip3 install -r requirements.txt`

## 用法

1. 編輯 `config.json`：公司名稱、品牌字、地址、網址
2. 編輯 `people.json`：每人一筆（檔名、姓、名、英文名、職稱、email、電話；沒有英文名就留空字串）
3. 執行：

```bash
python3 make_card.py            # 產生全部的人
python3 make_card.py 王小明      # 只產生某人
```

產出在 `output/`：

| 檔案 | 說明 |
|---|---|
| `名片_<檔名>.pdf` | 第 1 頁正面、第 2 頁背面，送印用 |
| `正面.svg`、`背面_<檔名>.svg` | 可用 Illustrator 修改 |
| `名片_預覽.jpg` | 正面加所有人背面的預覽圖 |

## 設定檔（config.json）

只要寫想改的欄位，其他用預設值（見 `make_card.py` 的 `DEFAULT`）。

| 欄位 | 說明 |
|---|---|
| `front.title` | 正面左上的大字 |
| `front.subtitles` | 正面右側的公司名稱（陣列，每行一個；不要就給 `[]`） |
| `front.brand` | 正面中間的英文品牌字（Futura） |
| `front.base` | 底色對角漸層的兩個顏色 |
| `front.glows` | 光暈：`[中心x, 中心y, 半徑x, 半徑y, 旋轉角, 顏色, 不透明度]`，單位 mm |
| `front.veil` | 上緣暗角強度 0–1（讓上方白字清楚） |
| `front.grain` | 點狀顆粒強度（0＝不要顆粒） |
| `front.grid_x`、`front.grid_y` | 白色格線的位置（mm） |
| `back.address`、`back.website` | 背面的地址與網址 |
| `back.text_color` | 背面字色 |
| `fonts` | 覆寫字型：`{"futura": ["/路徑/字型.ttf", 0]}` |
| `chrome` | Chrome 執行檔路徑（也可用環境變數 `CHROME`） |

## 送印提醒

- 色彩是 RGB，請印刷廠轉 CMYK 並先打樣，漸層的藍紫色和顆粒在紙上會跟螢幕不同
- 字型轉外框後不用附字型檔，但字型本身的授權請自行確認

## 授權

MIT

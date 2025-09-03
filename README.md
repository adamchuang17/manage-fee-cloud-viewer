# Manage Fee Cloud Viewer (簡版)

一個極簡的 Streamlit 雲端查詢 App：從 OneDrive 公開唯讀連結讀取 Excel，提供基本的過濾與統計。

## 使用方式（本機）
```bash
pip install -r requirements.txt
streamlit run app.py
```

## 部署（Streamlit Community Cloud）
1. 將此資料夾上傳到 GitHub（公開或私有皆可）。
2. 前往 https://share.streamlit.io/ 建立新 App，指向 `app.py`。
3. 部署完成後，把 App 網址提供給管理員即可。

## 注意
- OneDrive 連結需設為「任何人可檢視」。若讀取不到，勾選側邊欄「下載模式」或重新建立公開連結。
- 若仍無法使用 OneDrive，可改用 Google Drive 的公開連結（相同讀取方式）。

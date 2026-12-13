# 暖食堂 Pro：點餐網站＋管理後台

## 功能
- 顧客點餐頁：8 道預設餐點、購物車、修改數量、結帳。
- 管理後台：管理員登入、菜單新增/編輯/下架、訂單檢視/狀態更新/取消。
- Dashboard：今日訂單、今日營業額、累計訂單、累計營業額。
- SQLAlchemy 支援 SQLite 本機及 PostgreSQL 雲端資料庫。

## 本機執行
```bash
cd backend
python -m pip install -r requirements.txt
export ADMIN_USERNAME=admin
export ADMIN_PASSWORD='請換成自己的強密碼'
export SECRET_KEY='請設定一組隨機長字串'
python run.py
```
瀏覽器開啟 http://127.0.0.1:5000 ，後台位址為 http://127.0.0.1:5000/admin 。

## Render 更新部署
1. 將此專案內容上傳到 GitHub Repository（建議先備份舊版本）。
2. Render Web Service 的 Root Directory 設為 `backend`。
3. Build Command：`pip install -r requirements.txt`
4. Start Command：`gunicorn run:app`
5. 在 Render Environment 新增：
   - `ADMIN_USERNAME`：自訂管理員帳號
   - `ADMIN_PASSWORD`：Werkzeug 密碼雜湊值（見下方產生方式）
   - `SECRET_KEY`：一組長且隨機的秘密字串
   - `DATABASE_URL`：Render PostgreSQL 的 Internal Database URL
   - `COOKIE_SECURE`：`true`
6. Render 建立 PostgreSQL，將 Internal Database URL 設定到 `DATABASE_URL`。
7. 部署完成後，顧客頁為服務根網址，管理後台為服務網址加 `/admin`。

## 產生密碼雜湊
在本機 backend 目錄執行：
```bash
python -c "from werkzeug.security import generate_password_hash; print(generate_password_hash('換成你自己的密碼'))"
```
把輸出結果填入 Render 的 `ADMIN_PASSWORD`，不要將明文密碼寫入程式碼或 GitHub。

## 安全與資料
- 管理 API 需要登入 session。
- 菜單刪除採下架方式，避免影響歷史訂單。
- 取消訂單會保留紀錄，營業額統計會排除取消訂單。
- 正式營運前仍建議加入 CSRF 防護、備份、權限稽核、退款/付款流程及 HTTPS（Render 網址預設 HTTPS）。
- 資料庫請用 PostgreSQL 持久化，不要依賴 Render 免費服務的暫存檔案系統。

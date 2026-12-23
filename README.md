# fruit-bot

Bot tự chơi mini game xếp trái cây (Fruit Pop) trong cửa sổ game "ToW" trên Windows.
Chỉ dùng thư viện chuẩn Python 3.8+.

```powershell
python bot.py --dry                              # chỉ đọc bàn và gợi ý nước đi, không đụng chuột
python bot.py                                    # tự chơi; giữ ESC để dừng
python bot.py --until 23:59 --moves 100000       # chơi đến giờ hẹn, tự Rematch / mở lại mini game
python test_bot.py                               # kiểm tra luật chơi và solver
```

| File | Việc |
|---|---|
| `bot.py` | Đọc màn hình, mô phỏng luật, beam search, điều khiển chuột |
| `templates.json` | Mẫu màu để nhận dạng trái cây và nút bấm |
| `learn.py` | Tạo lại `templates.json` từ ảnh chụp đã gán nhãn (cần Pillow; ảnh mẫu không kèm repo) |
| `record.py` | Ghi lại cú bấm của người chơi để dạy bot cách mở mini game (cần Pillow) |

Bot được hiệu chỉnh theo giao diện tiếng Anh, cửa sổ tỉ lệ ngang. Giao diện khác cần lấy mẫu lại.

**Lưu ý:** dùng auto có thể vi phạm điều khoản của game và khiến tài khoản bị khoá. Tự chịu rủi ro.

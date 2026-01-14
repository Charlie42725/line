# lines 120–149
import os, threading
from collections import deque
from utils.constants import Now

pending_meta = deque()
pending_file = deque()
lock = threading.Lock()

def enqueue_meta(chat_id, from_uid, created_time):
    # 加入時間過濾：只處理程式啟動後的圖片
    if int(created_time) <= Now:
        print(f"[過濾] 跳過程式啟動前的圖片 metadata: {created_time} <= {Now}")
        return
        
    with lock:
        pending_meta.append({
            'chat_id': chat_id,
            'from_uid': from_uid,
            'created_time': created_time
        })
    try_pair()

def enqueue_file(data):
    with lock:
        pending_file.append({
            'data': data
        })
    try_pair()

def try_pair():
    with lock:
        if not pending_meta or not pending_file:
            return
        meta = pending_meta.popleft()
        file = pending_file.popleft()


        chat_id = meta['chat_id']
        created_time = meta['created_time']

        print(f"[+] 嘗試配對: {chat_id}, {created_time}")
        # 寫入data
        img_dir = os.path.join("chat_logs", str(chat_id), "images")
        os.makedirs(img_dir, exist_ok=True)
        filename = f"{created_time}.jpg"
        file_path = os.path.join(img_dir, filename)
        with open(file_path, 'wb') as f:
                f.write(file['data'])
        print(f"[+] Hook抓取JPEG: {filename}")


        # 寫入txt 聊天紀錄
        txt_dir = os.path.join("chat_logs", str(chat_id))
        os.makedirs(txt_dir, exist_ok=True)
        file_path = os.path.join(txt_dir, f"{chat_id}.txt")
        with open(file_path, "a", encoding="utf-8") as f:
            f.write(f"[{created_time}] {meta['from_uid']}: {created_time}.jpg已傳送\n")

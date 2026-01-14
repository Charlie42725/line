# lines 91–119
import json, os
from utils.constants import JSON_RE, REQUIRED_FIELDS, Now
from utils.utils import fix_double_encoded, validate_json_format
from core.pairing import enqueue_meta

seen = set()

def scan_chunk_for_json(chunk):
    for m in JSON_RE.finditer(chunk):
        raw = m.group()
        try:
            s = fix_double_encoded(raw)
            obj = json.loads(s)
            if validate_json_format(obj):
                unique_id = f"{obj.get('id', '')}_{obj.get('text', '')}"
                # print(unique_id not in seen)
                if unique_id not in seen and obj.get('createdTime') > Now:

                    seen.add(unique_id)
                    
                    chat_id = str(obj['chatId'])
                    from_uid = str(obj['from'])
                    created_time = str(obj['createdTime'])
                    text = str(obj['text'])
                    print(f"From: {from_uid} | Text: {text}")
                    # contentType = 0 文字
                    if obj['contentType'] == 0:

                        # 寫入txt 聊天紀錄
                        txt_dir = os.path.join("chat_logs", str(chat_id))
                        os.makedirs(txt_dir, exist_ok=True)
                        file_path = os.path.join(txt_dir, f"{chat_id}.txt")
                        with open(file_path, "a", encoding="utf-8") as f:
                            f.write(f"[{created_time}] {from_uid}: {text}\n")

                    # contentType = 1 圖片 
                    elif obj['contentType'] == 1:
                        enqueue_meta(chat_id, from_uid, created_time)
                    # contentType = 2 影片
                    elif obj['contentType'] == 2:
                        pass

        except:
            pass

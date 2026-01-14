import sys, psutil

from utils.image_filter import handle_decrypted_jpeg

def event_consumer(event_bus):
    while True:
        payload = event_bus.get()
        if payload['type'] == 'decrypted_jpeg':
            handle_decrypted_jpeg(payload)
        event_bus.task_done()

def find_pid(name: str) -> int:
    for p in psutil.process_iter(['name']):
        if p.info['name'] and p.info['name'].lower() == name.lower():
            return p.pid
    sys.exit(f"[!] 找不到行程 {name}")


def validate_json_format(json_obj):
    """
    驗證 JSON 物件是否包含必要欄位
    """
    if not isinstance(json_obj, dict):
        return False
    
    # 檢查是否包含所有必要欄位
    for field in ["chatId", "type"]:
        if field not in json_obj:
            return False
    
    return True

def fix_double_encoded(s: bytes) -> str:
    """
    把 'å¯ä»¥çš„å•¦' 這種二度編碼亂碼 → 正常 UTF-8 中文
    """
    try:
        return s.decode('latin1').encode('latin1').decode('utf-8')
    except UnicodeDecodeError:
        return s.decode('utf-8', 'ignore')


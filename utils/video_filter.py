import io
import hashlib
from typing import Optional, Tuple
from core.pairing import enqueue_file

# 影片格式的 Magic Bytes 判斷（更精確的檢測）
def detect_video_format_precise(data: bytes) -> Optional[str]:
    """精確檢測影片格式，避免誤判"""
    if len(data) < 16:
        return None
    
    # 先排除 JPEG 格式（避免誤判）
    if data[:2] == b'\xff\xd8':  # JPEG SOI
        return None
    
    # 排除 PNG 格式
    if data[:8] == b'\x89PNG\r\n\x1a\n':
        return None
    
    # 排除 GIF 格式
    if data[:6] in [b'GIF87a', b'GIF89a']:
        return None
    
    # MP4/M4V/3GP - 檢查 ftyp box
    if len(data) >= 8:
        # 前4字節是box size，第4-7字節應該是 'ftyp'
        if data[4:8] == b'ftyp':
            # 檢查brand (第8-11字節)
            if len(data) >= 12:
                brand = data[8:12]
                if brand in [b'mp41', b'mp42', b'isom', b'avc1', b'M4V ', b'M4A ']:
                    return 'mp4'
                elif brand == b'qt  ':
                    return 'mov'
                elif brand in [b'3gp4', b'3gp5', b'3gp6']:
                    return '3gp'
    
    # MKV/WebM - EBML header
    if data[:4] == b'\x1a\x45\xdf\xa3':
        # 進一步檢查是否為WebM或MKV
        if b'webm' in data[:100].lower():
            return 'webm'
        elif b'matroska' in data[:100].lower():
            return 'mkv'
        return 'mkv'  # 預設為mkv
    
    # AVI - RIFF header
    if data[:4] == b'RIFF' and len(data) >= 12:
        if data[8:12] == b'AVI ':
            return 'avi'
    
    # FLV
    if data[:4] == b'FLV\x01':
        return 'flv'
    
    # WMV/ASF
    if data[:8] == b'\x30\x26\xb2\x75\x8e\x66\xcf\x11':
        return 'wmv'
    
    return None

def calculate_video_hash(data: bytes) -> str:
    """計算影片數據的雜湊值"""
    return hashlib.md5(data).hexdigest()

def detect_video_format(data: bytes) -> Optional[str]:
    """檢測影片格式（保留舊API，內部調用新版本）"""
    return detect_video_format_precise(data)

def is_valid_video(data: bytes) -> bool:
    """檢查是否為有效的影片檔案"""
    try:
        video_format = detect_video_format(data)
        return video_format is not None
    except Exception:
        return False

def get_video_info(data: bytes) -> Tuple[str, int]:
    """獲取影片基本資訊"""
    try:
        video_format = detect_video_format(data) or 'unknown'
        file_size = len(data)
        return video_format, file_size
    except Exception:
        return 'unknown', 0

def is_valid_video_chunk(data: bytes, min_size: int = 10240) -> bool:
    """檢查是否為有效的影片chunk（至少10KB，避免抓到小片段）"""
    return len(data) >= min_size and detect_video_format_precise(data) is not None

def should_aggregate_video(data: bytes) -> bool:
    """判斷是否需要等待更多chunk來聚合完整影片"""
    if not is_valid_video(data):
        return False
    
    # 如果是影片但檔案很小，可能是不完整的chunk
    if len(data) < 100 * 1024:  # 小於100KB
        return True
    
    # TODO: 可以進一步檢查影片結構完整性
    return False

seen_video_hashes = set()

def handle_decrypted_video(payload):
    """處理解密後的影片（修改：避免抓到不完整片段）"""
    try:
        data = bytes(payload['data'])
        timestamp = payload.get('timestamp')
        chat_id = payload.get('chat_id', 'unknown')

        # 先確認不是圖片
        if data[:2] == b'\xff\xd8':  # JPEG
            return
        if data[:8] == b'\x89PNG\r\n\x1a\n':  # PNG
            return
        if data[:6] in [b'GIF87a', b'GIF89a']:  # GIF
            return

        # 檢查是否為有效影片（提高最小大小要求）
        if not is_valid_video_chunk(data, min_size=50*1024):  # 至少50KB
            return
            
        # 如果是影片但可能不完整，暫不處理（等待聚合）
        if should_aggregate_video(data):
            print(f"[i] 偵測到影片chunk，但可能不完整，大小: {len(data)/1024:.1f}KB")
            return

        video_hash = calculate_video_hash(data)
        if video_hash in seen_video_hashes:
            return
            
        # 獲取影片資訊
        video_format, file_size = get_video_info(data)
        size_mb = file_size / (1024 * 1024)
        
        # 只處理合理大小的影片（避免小片段）
        if size_mb < 0.1:  # 小於100KB
            print(f"[i] 跳過過小的影片片段: {size_mb*1024:.1f}KB")
            return
        
        print(f"[+] 發現完整 {video_format.upper()} 影片，大小: {size_mb:.2f}MB，Hash: {video_hash[:8]}...")
        
        seen_video_hashes.add(video_hash)
        
        # 建立影片存放目錄
        import os
        video_dir = os.path.join("chat_logs", str(chat_id), "videos")
        os.makedirs(video_dir, exist_ok=True)
        filename = f"{timestamp}.{video_format}"
        file_path = os.path.join(video_dir, filename)
        
        # 存檔
        with open(file_path, 'wb') as f:
            f.write(data)
        
        enqueue_file(filename)
        print(f"[+] 影片已儲存: {file_path}")
        
    except Exception as e:
        print(f"[!] 處理Hook影片時出錯: {e}")

def detect_media_type(data: bytes) -> str:
    """統一檢測媒體類型（圖片或影片）"""
    if is_valid_video(data):
        return 'video'
    
    # 檢查是否為圖片（使用現有的圖片檢測）
    try:
        from PIL import Image
        img = Image.open(io.BytesIO(data))
        img.verify()
        return 'image'
    except Exception:
        pass
    
    return 'unknown'
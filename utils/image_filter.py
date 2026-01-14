# is_valid_jpeg, is_gray_or_incomplete_image, calculate_image_hash
import io, os
import hashlib
import numpy as np

from PIL import Image
from core.pairing import enqueue_file

def calculate_image_hash(data: bytes) -> str:
    return hashlib.md5(data).hexdigest()

def is_valid_jpeg(data: bytes) -> bool:
    try:
        # 檢查 JPEG 文件頭
        if len(data) < 10:
            return False
        if data[0] != 0xFF or data[1] != 0xD8:  # JPEG 文件頭標識
            return False
            
        # 嘗試打開圖片，允許截斷的圖片
        img = Image.open(io.BytesIO(data))
        
        # 設置允許載入截斷的圖片
        from PIL import ImageFile
        ImageFile.LOAD_TRUNCATED_IMAGES = True
        
        # 嘗試載入圖片而不是驗證
        img.load()
        
        # 檢查基本尺寸
        width, height = img.size
        if width < 10 or height < 10:
            return False
            
        return True
    except Exception:
        return False

def is_gray_or_incomplete_image(data: bytes) -> bool:
    try:
        # 設置允許載入截斷的圖片
        from PIL import ImageFile
        ImageFile.LOAD_TRUNCATED_IMAGES = True
        
        img = Image.open(io.BytesIO(data))
        if img.mode != 'RGB':
            img = img.convert('RGB')
        img_array = np.array(img)
        height, width = img_array.shape[:2]
        
        # 只過濾太小的圖片
        if width < 50 or height < 50:
            print(f"[過濾] 圖片太小: {width}x{height}")
            return True
            
        # 計算色彩豐富度 - 更寬鬆的標準
        r, g, b = img_array[:,:,0], img_array[:,:,1], img_array[:,:,2]
        
        # 檢查是否為純灰色圖片（更嚴格的判斷）
        gray_mask = (abs(r-g)<5) & (abs(g-b)<5) & (abs(r-b)<5)  # 降低容差
        gray_ratio = np.sum(gray_mask) / (height*width)
        
        # 只有當95%以上都是相同灰色才過濾
        if gray_ratio > 0.95:
            print(f"[過濾] 純灰色圖片，灰度比例: {gray_ratio:.2%}")
            return True
            
        # 檢查色彩變化 - 更寬鬆的標準
        color_variance = np.var(img_array.reshape(-1,3), axis=0).mean()
        if color_variance < 10:  # 降低門檻值，只過濾完全無變化的圖片
            print(f"[過濾] 無色彩變化圖片，變化值: {color_variance:.2f}")
            return True
            
        return False
    except Exception as e:
        # 不要打印錯誤訊息，直接返回 False（不過濾）
        return False

def is_line_avatar(data: bytes) -> bool:
    """
    檢測是否為 LINE 頭貼圖片
    LINE 頭貼通常特徵：
    - 小尺寸正方形 (常見: 100x100, 200x200, 300x300)
    - 文件大小較小
    """
    try:
        # 將 bytes 轉換為 PIL Image
        img = Image.open(io.BytesIO(data))
        width, height = img.size
        file_size = len(data)
        
        # 檢查是否為正方形
        if width != height:
            return False
            
        # 檢查常見的頭貼尺寸範圍
        avatar_sizes = [100, 200, 300, 400]  # 常見頭貼尺寸
        size_tolerance = 10  # 允許的尺寸誤差
        
        is_avatar_size = any(
            abs(width - size) <= size_tolerance 
            for size in avatar_sizes
        )
        
        # 檢查文件大小 (頭貼通常較小，一般小於 50KB)
        is_small_file = file_size < 50 * 1024  # 50KB
        
        # 如果符合頭貼尺寸且文件較小，判定為頭貼
        if is_avatar_size and is_small_file:
            print(f"[過濾] 檢測到疑似頭貼: {width}x{height}, 大小: {file_size} bytes")
            return True
            
        return False
        
    except Exception as e:
        print(f"[錯誤] 頭貼檢測失敗: {e}")
        return False

def enhance_image_quality(data: bytes) -> bytes:
    """
    使用AI技術增強圖片品質
    適用於低品質、模糊或灰色圖片
    """
    try:
        # 設置允許載入截斷的圖片
        from PIL import ImageFile
        ImageFile.LOAD_TRUNCATED_IMAGES = True
        
        img = Image.open(io.BytesIO(data))
        if img.mode != 'RGB':
            img = img.convert('RGB')
        img_array = np.array(img)
        
        # 1. 自動對比度增強
        from PIL import ImageEnhance
        
        # 增強對比度
        enhancer = ImageEnhance.Contrast(img)
        img = enhancer.enhance(1.2)  # 增強20%對比度
        
        # 增強色彩飽和度
        enhancer = ImageEnhance.Color(img)
        img = enhancer.enhance(1.3)  # 增強30%飽和度
        
        # 增強亮度
        enhancer = ImageEnhance.Brightness(img)
        img = enhancer.enhance(1.1)  # 增強10%亮度
        
        # 銳化
        enhancer = ImageEnhance.Sharpness(img)
        img = enhancer.enhance(1.2)  # 增強20%銳化
        
        # 轉換回 bytes
        output = io.BytesIO()
        img.save(output, format='JPEG', quality=95, optimize=True)
        enhanced_data = output.getvalue()
        
        print(f"[AI增強] 圖片增強完成，原始: {len(data)} bytes -> 增強後: {len(enhanced_data)} bytes")
        return enhanced_data
        
    except Exception as e:
        print(f"[錯誤] AI增強失敗: {e}")
        return data  # 失敗時返回原圖

def is_low_quality_image(data: bytes) -> bool:
    """
    檢測是否為低品質圖片（需要AI增強）
    """
    try:
        # 設置允許載入截斷的圖片
        from PIL import ImageFile
        ImageFile.LOAD_TRUNCATED_IMAGES = True
        
        img = Image.open(io.BytesIO(data))
        if img.mode != 'RGB':
            img = img.convert('RGB')
        img_array = np.array(img)
        
        # 檢查色彩變化
        color_variance = np.var(img_array.reshape(-1,3), axis=0).mean()
        
        # 檢查對比度
        gray = np.mean(img_array, axis=2)
        contrast = np.std(gray)
        
        # 低品質圖片特徵：色彩變化小且對比度低
        if color_variance < 50 and contrast < 30:
            return True
            
        return False
        
    except Exception:
        return False

seen_hashes = set()

def handle_decrypted_jpeg(payload):
        try:
            data = bytes(payload['data'])

            img_hash = calculate_image_hash(data)
            if img_hash in seen_hashes:
                return
            if not is_valid_jpeg(data):
                return
            seen_hashes.add(img_hash)
            
            # 過濾明顯的垃圾圖片
            if is_gray_or_incomplete_image(data):
                return
                
            # 過濾 LINE 頭貼
            if is_line_avatar(data):
                return
            
            # AI增強低品質圖片
            if is_low_quality_image(data):
                print("[AI增強] 檢測到低品質圖片，正在增強...")
                data = enhance_image_quality(data)
            
            enqueue_file(data)
            

        except Exception as e:
            print(f"[!] 處理Hook JPEG時出錯: {e}")
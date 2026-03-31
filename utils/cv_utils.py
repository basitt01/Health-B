import cv2
import numpy as np
from scipy.signal import find_peaks, savgol_filter

def is_valid_ecg(img):
    """
    Forensic Check: Ensures the image has enough sharp edges to be a graph.
    np.count_nonzero is faster and more accurate for binary density.
    """
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, 50, 150)
    edge_density = np.count_nonzero(edges) / edges.size
    return edge_density > 0.005 

def process_ecg_image(image_bytes):
    """
    The Advanced Deep-Scan CV Engine.
    Uses Otsu's Binarization for dynamic lighting adaptation.
    """
    # 1. Decode Image
    nparr = np.frombuffer(image_bytes, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    
    if img is None or not is_valid_ecg(img):
        return None

    # 2. Grid Removal via HSV Color Space
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    lower_red1 = np.array([0, 50, 50])
    upper_red1 = np.array([10, 255, 255])
    lower_red2 = np.array([170, 50, 50])
    upper_red2 = np.array([180, 255, 255])
    
    mask1 = cv2.inRange(hsv, lower_red1, upper_red1)
    mask2 = cv2.inRange(hsv, lower_red2, upper_red2)
    grid_mask = cv2.bitwise_or(mask1, mask2)
    
    # Paint the grid pixels white to isolate the dark signal
    clean_img = img.copy()
    clean_img[grid_mask > 0] = [255, 255, 255]
    
    # 3. Dynamic Thresholding (Otsu's Method)
    gray_signal = cv2.cvtColor(clean_img, cv2.COLOR_BGR2GRAY)
    # Otsu's method automatically finds the best threshold for binarization
    _, binary_signal = cv2.threshold(gray_signal, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    
    # 4. Vectorized Signal Extraction
    # Scanning column by column to find the vertical center of the signal
    rows, cols = binary_signal.shape
    raw_signal = []
    for x in range(cols):
        column = binary_signal[:, x]
        pixels = np.where(column == 255)[0]
        if len(pixels) > 0:
            raw_signal.append(rows - np.mean(pixels))
        else:
            # Fallback to last known value or baseline
            raw_signal.append(raw_signal[-1] if raw_signal else rows/2)

    # 5. Signal Smoothing & Peak Detection
    # Savitzky-Golay maintains the peak's 'sharpness' for better BPM accuracy
    cleaned_signal = savgol_filter(raw_signal, window_length=15, polyorder=3)
    
    # distance=50 is a heuristic for ~300ms, typical for R-peak intervals
    peaks, _ = find_peaks(cleaned_signal, distance=50, height=np.mean(cleaned_signal))

    return {
        'original': img,
        'processed_mask': binary_signal,
        'signal': cleaned_signal,
        'r_peaks': peaks
    }
import os
import time
import csv
from appium import webdriver as appium_webdriver
from appium.options.android import UiAutomator2Options
from appium.webdriver.common.appiumby import AppiumBy
from selenium import webdriver as selenium_webdriver
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.common.by import By

# --- KONFIGURASI ---
PATH_HP_DOWNLOAD = "/sdcard/Download/cari_stok.jpg"
FILE_OUTPUT = "data_riset_hybrid.csv"

# Konfigurasi Appium (HP Samsung Mazor)
app_options = UiAutomator2Options()
app_options.platform_name = "Android"
app_options.automation_name = "UiAutomator2"
app_options.device_name = "R9RYC012GVH" 
app_options.app_package = "com.shopee.id"
app_options.app_activity = "com.shopee.app.ui.home.HomeActivity_"
app_options.no_reset = True 
# Tambahkan timeout agar sesi tidak gampang mati
app_options.set_capability("appium:newCommandTimeout", 300)

def hubungkan_ke_chrome():
    chrome_options = ChromeOptions()
    chrome_options.add_experimental_option("debuggerAddress", "127.0.0.1:9222")
    return selenium_webdriver.Chrome(options=chrome_options)

def cari_link_web(keyword):
    """Mencari link di Chrome Acer Aspire 3 berdasarkan nama produk"""
    try:
        web_driver = hubungkan_ke_chrome()
        url_cari = f"https://shopee.co.id/search?keyword={keyword.replace(' ', '%20')}"
        web_driver.get(url_cari)
        time.sleep(2)
        item = web_driver.find_element(By.CSS_SELECTOR, "a[data-sqp='item']")
        return item.get_attribute("href")
    except:
        return "N/A"

def scrap_layar_hp(driver, data_set):
    """Logika pembersihan data produk grosir"""
    try:
        elements = driver.find_elements(AppiumBy.CLASS_NAME, "android.widget.TextView")
        temp_texts = [el.text.strip() for el in elements if el.text.strip()]
        
        for i in range(len(temp_texts)):
            if "Rp" in temp_texts[i]:
                try:
                    nama_raw = temp_texts[i-1]
                    nama = nama_raw[1:] if (nama_raw.startswith('0') and len(nama_raw) > 5) else nama_raw
                    harga = temp_texts[i]
                    terjual = "0"
                    lokasi = "N/A"

                    for j in range(1, 6):
                        if i+j < len(temp_texts):
                            val = temp_texts[i+j]
                            if "terjual" in val.lower() or "terlaris" in val.lower():
                                terjual = val[2:] if val.startswith('0 ') else val
                            elif any(x in val.upper() for x in ["KOTA", "KAB.", "JAKARTA", "BARAT", "UTARA", "SELATAN", "TIMUR"]):
                                lokasi = val

                    if len(nama) > 10:
                        data_set.add((nama, harga, terjual, lokasi))
                except:
                    continue
    except Exception as e:
        print(f"[!] Gagal scrap layar: {e}")

def jalankan_hybrid_riset(path_gambar_laptop, control_obj):
    # 1. Kirim Gambar via ADB
    print(f"[*] Mengirim gambar ke Samsung...")
    os.system(f"adb push '{path_gambar_laptop}' {PATH_HP_DOWNLOAD}")

    # 2. Jalankan Appium dengan penanganan Sesi
    print("[*] Menghubungkan ke Appium Server...")
    app_driver = None
    try:
        app_driver = appium_webdriver.Remote("http://127.0.0.1:4723", options=app_options)
        
        print("[+] Silakan klik kamera di HP. Robot mulai dalam 10 detik...")
        time.sleep(10)

        koleksi_hp = set()
        
        while control_obj.robot_berjalan:
            try:
                if app_driver.session_id is None: break
                
                scrap_layar_hp(app_driver, koleksi_hp)
                
                # TAMBAHKAN BARIS INI: Update jumlah ke objek kontrol
                control_obj.jumlah_terkumpul = len(koleksi_hp) 
                
                print(f"[+] Data Terkumpul: {control_obj.jumlah_terkumpul}")
                
                size = app_driver.get_window_size()
                app_driver.swipe(size['width']/2, size['height']*0.8, size['width']/2, size['height']*0.3, 700)
                time.sleep(3)
                
                # Berhenti otomatis jika target 100 tercapai
                if not control_obj.robot_berjalan or len(koleksi_hp) >= 100:
                    break
            except Exception as e:
                print(f"[!] Sesi terganggu saat scroll: {e}")
                break

        print(f"[*] Riset visual selesai. Mencari link...")

        # 3. Gabungkan dengan Selenium
        data_final = []
        for item in list(koleksi_hp):
            nama, harga, terjual, lokasi = item
            link = cari_link_web(nama) 
            data_final.append([nama, harga, terjual, lokasi, link])
            time.sleep(0.5)

        # 4. Simpan ke CSV untuk Random Forest Mazor
        with open(FILE_OUTPUT, mode='w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['Nama Produk', 'Harga', 'Terjual', 'Lokasi', 'Link'])
            writer.writerows(data_final)
            
        return data_final

    except Exception as e:
        print(f"❌ Error Fatal: {e}")
        return []
    finally:
        if app_driver:
            try:
                app_driver.quit()
            except:
                pass
        control_obj.robot_berjalan = False
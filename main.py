import pandas as pd
import glob
import os
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.naive_bayes import MultinomialNB

# --- SETUP AI ---
vectorizer = None
model = None
responses_map = {}

def training_bot():
    global vectorizer, model, responses_map
    semua_file = glob.glob('dataset_*.csv')
    if semua_file:
        df_train = pd.concat([pd.read_csv(f) for f in semua_file], ignore_index=True)
        df_resp = pd.read_csv('responses.csv')
        responses_map = dict(zip(df_resp['intent'], df_resp['jawaban']))
        
        vectorizer = CountVectorizer(token_pattern=r"(?u)\b\w+\b")
        X = vectorizer.fit_transform(df_train['pertanyaan'].astype(str).str.lower())
        y = df_train['intent']
        
        model = MultinomialNB()
        model.fit(X, y)
        print("[*] AI Engine: Training Selesai.")
    else:
        print("[!] Dataset tidak ditemukan.")

# Jalankan training saat module di-import
training_bot()

def balas_chat(teks_user):
    teks_bersih = teks_user.lower().strip()

    # Logika Naive Bayes untuk tanya harga/stok aksesoris
    try:
        vektor_input = vectorizer.transform([teks_bersih])
        prediksi = model.predict(vektor_input)[0]
        prob = max(model.predict_proba(vektor_input)[0])
        
        if prob < 0.3:
            return "Maaf Mazor, saya kurang paham. Gunakan tombol kamera untuk riset visual Shopee."
        
        return responses_map.get(prediksi, "Respon belum diatur di responses.csv.")
    except:
        return "Sistem chatbot sibuk."

# Bagian if __name__ == "__main__" bisa dihapus atau dikosongkan jika pakai Flask
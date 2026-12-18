"""İnme riski tahmini — Streamlit arayüzü.

Çalıştırma (proje klasöründe):
    pip install -r requirements.txt
    streamlit run app.py

Model dosyası (models/inme_modeli.joblib) notebook'un son bölümünde oluşturulur.

Bu bir eğitim projesidir, tıbbi karar aracı değildir.
"""
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import streamlit as st

# VS Code'daki "Run" düğmesi dosyayı "python app.py" olarak çalıştırır.
# Bu durumda uygulamayı otomatik olarak "streamlit run app.py" ile yeniden başlatıyoruz.
if __name__ == "__main__" and not st.runtime.exists():
    from streamlit.web import cli as stcli
    sys.argv = ["streamlit", "run", sys.argv[0]]
    sys.exit(stcli.main())

MODEL_YOLU = Path(__file__).parent / "models" / "inme_modeli.joblib"

# Arayüzde Türkçe gösterilen seçeneklerin, modelin beklediği değerlere karşılıkları
CINSIYET = {"Kadın": "Female", "Erkek": "Male"}
EVET_HAYIR = {"Hayır": 0, "Evet": 1}
EVLILIK = {"Evet": "Yes", "Hayır": "No"}
CALISMA = {
    "Özel sektör": "Private",
    "Serbest meslek": "Self-employed",
    "Kamu": "Govt_job",
    "Çocuk": "children",
    "Hiç çalışmamış": "Never_worked",
}
YERLESIM = {"Kentsel": "Urban", "Kırsal": "Rural"}
SIGARA = {
    "Hiç içmemiş": "never smoked",
    "Bırakmış": "formerly smoked",
    "İçiyor": "smokes",
    "Bilinmiyor": "Unknown",
}
RENKLER = {"Düşük": "#55A868", "Orta": "#E1A43B", "Yüksek": "#C44E52"}

st.set_page_config(page_title="İnme Riski Tahmini", page_icon="🧠", layout="centered")


@st.cache_resource
def model_yukle():
    return joblib.load(MODEL_YOLU)


def risk_hesapla(paket, girdi):
    """Tek kişilik girdiyi modele verir; (skor, risk seviyesi) döndürür."""
    X = pd.DataFrame([girdi])[paket["sutunlar"]]
    skor = float(paket["model"].predict_proba(X)[0, 1])
    if skor < paket["esik"]:
        seviye = "Düşük"
    elif skor < paket["yuksek_risk_esigi"]:
        seviye = "Orta"
    else:
        seviye = "Yüksek"
    return skor, seviye


st.title("🧠 İnme Riski Tahmini")
st.warning("**Bu bir eğitim projesidir, tıbbi karar aracı değildir.** "
           "Sonuçlar bir doktor değerlendirmesinin yerini tutmaz.")

if not MODEL_YOLU.exists():
    st.error("Model dosyası bulunamadı. Önce `notebooks/inme_tahmini.ipynb` "
             "notebook'unu baştan sona çalıştırın (Run All).")
    st.stop()

paket = model_yukle()

st.subheader("Kişi bilgileri")
sol, sag = st.columns(2)
with sol:
    yas = st.slider("Yaş", min_value=1, max_value=82, value=60)
    cinsiyet = st.radio("Cinsiyet", list(CINSIYET), horizontal=True)
    hipertansiyon = st.radio("Hipertansiyon", list(EVET_HAYIR), horizontal=True)
    kalp = st.radio("Kalp hastalığı", list(EVET_HAYIR), horizontal=True)
    evlilik = st.radio("Hiç evlenmiş mi?", list(EVLILIK), horizontal=True)
with sag:
    seker = st.number_input("Ortalama kan şekeri (mg/dL)", min_value=50.0,
                            max_value=300.0, value=100.0, step=1.0)
    bmi_bilinmiyor = st.checkbox("BMI bilinmiyor")
    bmi = st.number_input("BMI (kg/m²)", min_value=10.0, max_value=60.0, value=27.0,
                          step=0.1, disabled=bmi_bilinmiyor)
    calisma = st.selectbox("Çalışma türü", list(CALISMA))
    yerlesim = st.radio("Yaşadığı yer", list(YERLESIM), horizontal=True)
    sigara = st.selectbox("Sigara", list(SIGARA))

girdi = {
    "gender": CINSIYET[cinsiyet],
    "age": float(yas),
    "hypertension": EVET_HAYIR[hipertansiyon],
    "heart_disease": EVET_HAYIR[kalp],
    "ever_married": EVLILIK[evlilik],
    "work_type": CALISMA[calisma],
    "Residence_type": YERLESIM[yerlesim],
    "avg_glucose_level": float(seker),
    "bmi": np.nan if bmi_bilinmiyor else float(bmi),
    "smoking_status": SIGARA[sigara],
}

if st.button("Riski hesapla", type="primary", use_container_width=True):
    skor, seviye = risk_hesapla(paket, girdi)
    oran = paket["seviye_inme_orani"][seviye]
    genel = 100 * paket["genel_inme_orani"]

    st.markdown(
        f"<div style='padding:1rem;border-radius:0.5rem;background:{RENKLER[seviye]};"
        f"color:white;text-align:center;font-size:1.6rem;font-weight:600'>"
        f"Risk seviyesi: {seviye}</div>",
        unsafe_allow_html=True,
    )
    st.write("")
    c1, c2 = st.columns(2)
    c1.metric("Bu gruptaki gerçek inme oranı", f"%{oran:.1f}",
              help="Eğitim verisinde bu risk grubuna düşen kişilerde gözlenen inme oranı.")
    c2.metric("Verideki genel inme oranı", f"%{genel:.1f}")

    st.caption(
        f"Model skoru: {skor:.2f} (eşikler: düşük < {paket['esik']:.2f} ≤ orta < "
        f"{paket['yuksek_risk_esigi']:.2f} ≤ yüksek). Model dengeli sınıf ağırlığıyla "
        "eğitildiği için skor bir olasılık değildir; risk grubunu belirlemek için kullanılır."
    )

with st.expander("Model hakkında"):
    st.markdown(
        "- **Model:** Dengeli sınıf ağırlıklı Lojistik Regresyon (scikit-learn Pipeline).\n"
        "- **Veri:** Kaggle *Stroke Prediction Dataset*, 5110 kişi, %4,9 inme.\n"
        "- **Eşik:** Tarama amacıyla duyarlılık ≥ %85 hedefiyle seçildi. Testte inme "
        "vakalarının %84'ü yakalandı.\n"
        "- **Sınırlılık:** Modelin ayırt etme gücünün büyük kısmı yaştan geliyor. Bilinen risk "
        "faktörü olmayan genç hastaları kaçırabilir.\n"
        "- Ayrıntılar için `notebooks/inme_tahmini.ipynb` ve `README.md`."
    )

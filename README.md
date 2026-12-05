# PUMP RADAR AI — iPhone + bilgisayar web sürümü

Bu tek uygulama hem bilgisayar tarayıcısında hem iPhone Safari'de açılacak şekilde tasarlanmıştır. Aynı URL ve aynı canlı piyasa verileri kullanılır; ayrı iPhone uygulaması kurmaya gerek yoktur.

## Yayına alma (ücretsiz başlangıç seçeneği: Streamlit Community Cloud)

1. ZIP'i açın.
2. İçindeki `PUMP_RADAR_AI_mobile` klasöründeki dosyaları bir GitHub deposuna yükleyin.
3. https://share.streamlit.io adresinde GitHub ile oturum açın.
4. **Create app** seçin; depo, dal ve ana dosya olarak `app.py` seçin.
5. Deploy tamamlanınca Streamlit size bir HTTPS adresi verir.
6. Aynı adresi bilgisayarda tarayıcıda, iPhone'da Safari'de açın.
7. iPhone'da Safari paylaş düğmesi → **Ana Ekrana Ekle** ile simge oluşturabilirsiniz.

## Çalıştırma / yerel test
Python 3.10+:
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Önemli
- Bu sürüm herkese açık Binance Futures piyasa verilerini okur; API anahtarı veya işlem izni istemez.
- Uygulama emir göndermez.
- Streamlit Community Cloud'da yayınlanan bağlantı, ayarlara bağlı olarak başkaları tarafından da açılabilir. Kişisel kullanım için erişim kontrolü/kimlik doğrulama eklenmeden hassas bilgi koymayın.
- Uygulama her taramada çok sayıda REST isteği atabilir; tüm paritelerde tarama yavaşlayabilir veya API limitine takılabilir. Yayına almadan önce küçük tarama limitiyle test edin.
- iPhone ana ekranına ekleme, uygulamayı web kısayolu olarak açar; App Store uygulaması değildir. Arka planda sürekli tarama ve yerel push bildirimleri bu prototipte yoktur.

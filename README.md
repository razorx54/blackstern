# BLACKSTERN LIVE MARKET

SMF forumunda BBCode `IMG` etiketi ile gösterilebilen, Flask ve Pillow kullanan canlı hammadde piyasası MVP’si. Uygulama tek bir arka plan simülasyonu üretir ve tüm ziyaretçilere aynı JPEG frame’ini paylaşır.

## Yerel çalıştırma

Windows’ta `start_windows.bat` dosyasını çalıştırın. Betik proje içindeki `.venv` ortamını oluşturur, bağımlılıkları kurar ve sunucuyu başlatır. Sonra `http://127.0.0.1:5000` adresini açın.

Manuel kurulum için `python -m venv .venv`, `.venv\Scripts\activate` ve `pip install -r requirements.txt` komutlarını kullanabilirsiniz.

## Uç noktaları

`/` ön izleme, `/live` MJPEG akışı, `/snapshot.png` statik görsel, `/animated.gif` animasyonlu görsel, `/api/market` JSON veri ve `/health` sağlık kontrolü sağlar. SMF için örnek kullanım ` [img]https://alan-adiniz/snapshot.png[/img] ` şeklindedir.

## Test

`.venv\Scripts\python -m pytest` komutu temel uç nokta ve veri şekli testlerini çalıştırır.

## Dağıtım

`render.yaml`, ücretsiz Render web servisi için tek worker ve thread tabanlı ayarları içerir. GitHub veya Render bağlantısı bu projede yapılmamıştır.

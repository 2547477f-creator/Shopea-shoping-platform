import os
import threading
import webbrowser
from main import create_app

env = os.environ.get('FLASK_ENV', 'development')
app = create_app(env)


def open_browser(port: int):
    webbrowser.open_new(f"http://127.0.0.1:{port}/")


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    debug = env == 'development'

    # ในโหมด debug ของ Flask (มี Werkzeug reloader) ให้เปิดเบราว์เซอร์เฉพาะใน child process ตัวจริงเท่านั้น
    # เพื่อป้องกันไม่ให้เด้งเปิดแท็บเบราว์เซอร์ซ้ำ 2 ครั้ง
    if not debug or os.environ.get('WERKZEUG_RUN_MAIN') == 'true':
        threading.Timer(1.25, open_browser, args=[port]).start()

    app.run(host='0.0.0.0', port=port, debug=debug)

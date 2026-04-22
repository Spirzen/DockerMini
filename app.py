from flask import Flask

app = Flask(__name__)

@app.route("/")
def hello():
    return "<h1>Привет из DockerMini!</h1><p>Приложение работает.</p>"

if __name__ == "__main__":
    # host='0.0.0.0' позволяет доступу извне контейнера
    app.run(host="0.0.0.0", port=5000)
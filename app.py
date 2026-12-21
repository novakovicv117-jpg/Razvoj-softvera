from flask import Flask

app = Flask(__name__)


@app.route("/")
def pocetna():
    return "Dobro došli!"


if __name__ == "__main__":
    app.run(debug=True)

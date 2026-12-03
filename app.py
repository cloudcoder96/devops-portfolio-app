from flask import Flask, jsonify

app = Flask(__name__)

@app.route("/")
def home():
    return(
        "<h1>DevOps Portfolio App</h1>"
        "<p>Running in Docker, Deployed with terraform.</p>"
  
    )
@app.route("/health")
def health():
    return jsonify(status = "ok"),200


if __name__ == "__main__":
    app.run(host="0.0.0.0",port=5000)
    

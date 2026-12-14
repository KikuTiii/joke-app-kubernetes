import random
import socket
from flask import Flask

app = Flask(__name__)

JOKES = [
    "What has an eye, but cannot see? A needle.",
    "What kind of tree fits in your hand? A Palm tree.",
    "Whats gets we while drying? A towel.",
    "Why can't a bicycle stand on its own? It's two tired",
    # New jokes for v2
    "Why did the math book look sad? it had too many problems.",
    "I'm reading a book on anti-gravity. It's impossible to put down!"
]

@app.route("/")
def tell_a_joke():
    joke = random.choice(JOKES)
    hostname = socket.gethostname()
    # Add a V2 marker to the output
    return f"{joke}\n[V2] (Serverd by: {hostname})\n"

if __name__ == "__main__":
    app.run(host='0.0.0.0', port=8080)

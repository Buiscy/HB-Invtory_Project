import json
from http.server import HTTPServer, SimpleHTTPRequestHandler

class MockServer(SimpleHTTPRequestHandler):

    def do_POST(self):
        if self.path != "/query":
            self.send_error(404)
            return

        length = int(self.headers["Content-Length"])
        data = json.loads(self.rfile.read(length))

        question = data["query"]

        answer = {
            "answer": "You asked: " + question
        }

        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()

        self.wfile.write(json.dumps(answer).encode("utf-8"))


server = HTTPServer(("127.0.0.1", 8000), MockServer)
server.serve_forever()
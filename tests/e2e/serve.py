#!/usr/bin/env python3
# Licensed to the Apache Software Foundation (ASF) under one or more
# contributor license agreements. See the NOTICE file distributed with
# this work for additional information regarding copyright ownership.
# The ASF licenses this file to You under the Apache License, Version 2.0.
# You may obtain a copy at http://www.apache.org/licenses/LICENSE-2.0

"""Serve local test artifacts with room for concurrent browser asset requests."""

import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import re
import shlex
from urllib.parse import quote, unquote, urlsplit

# Apache backreferences ($1) in a RedirectMatch target.
BACKREFERENCE = re.compile(r"\$(\d)")


class ArtifactServer(ThreadingHTTPServer):
    # Python 3.13 defaults to five queued connections; concurrent browser
    # font and avatar requests can overflow that queue on macOS.
    request_queue_size = 128


def redirect_rules(directory):
    """Read the artifact's root RedirectMatch rules, as Apache would apply them."""
    path = Path(directory) / ".htaccess"
    rules = []
    if path.is_file():
        for line in path.read_text().splitlines():
            words = shlex.split(line, comments=True)
            if len(words) in (3, 4) and words[0] == "RedirectMatch" and words[1].isdigit():
                rules.append((int(words[1]), re.compile(words[2]), words[3] if len(words) == 4 else None))
    return rules


class ArtifactHandler(SimpleHTTPRequestHandler):
    rules = ()
    # Apache serves SVG as an image whatever the host's mime.types says.
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".svg": "image/svg+xml"}

    def send_head(self):
        request = urlsplit(self.path)
        # mod_alias matches the decoded path. Keep the query opaque and
        # re-encode captures before writing the Location header.
        path = unquote(request.path)
        # Apache applies RedirectMatch rules in file order; the first match wins.
        for status, pattern, target in self.rules:
            match = pattern.search(path)
            if not match:
                continue
            if target is None or not 300 <= status < 400:
                self.send_error(status)
                return None
            location = BACKREFERENCE.sub(lambda ref: match.group(int(ref[1])) or "", target)
            location = quote(location, safe="/!$&'()*+,-.:;=@_~")
            query = request.query
            self.send_response(status)
            self.send_header("Location", location + (f"?{query}" if query else ""))
            self.send_header("Content-Length", "0")
            self.end_headers()
            return None
        return super().send_head()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("port", type=int, nargs="?", default=8000)
    parser.add_argument("--bind", default="127.0.0.1")
    parser.add_argument("--directory", default=".")
    args = parser.parse_args()
    handler = partial(type("Handler", (ArtifactHandler,), {"rules": redirect_rules(args.directory)}),
                      directory=args.directory)
    with ArtifactServer((args.bind, args.port), handler) as server:
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()

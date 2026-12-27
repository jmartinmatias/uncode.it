"""Three ready tools, so that most setups need no function of your own: `api` calls one address, `mail` sends one
mail, `run` starts one program. CASES.md has setups to copy.

What the agent writes goes into the gaps you leave, such as {pull}, and nowhere else. `args` says what fits there:
  "pull": (1, 500)            a whole number from 1 to 500
  "commit": "[0-9a-f]{40}"    one line of at most 200 characters that this pattern fits from end to end
  "text": 1000                any text of at most 1000 characters
  "server": {"test": 4711}    one of these names: the person reads the name, the service gets what stands behind it
A call that fails says NotDone (nothing was done) or Unsure (it may have been done: look there first)."""
import base64, contextlib, json, os, re, select, signal, socket, ssl, subprocess, threading, time, unicodedata
import email.message, email.policy, email.utils, http.client, smtplib, urllib.parse
import broker

SECRETS = "/var/lib/uncode/secrets"
SECONDS = 30                    # for one call of api or mail, however slowly the other side speaks
ANSWER, ROOM = 2000, 65536      # characters of an answer that go to the agent and the log; bytes of it that are looked at
GAP = re.compile(r"\{([a-z_]+)\}")
hidden = set()                  # every secret that was read: none of them leaves in a result or an error


class NotDone(Exception): """Nothing was done outside."""
class Unsure(Exception): """It may have been done."""


def secret(name):
    """What `sudo uncode secret NAME` keeps."""
    path = os.path.join(SECRETS, name)
    if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*", name) or not os.path.exists(path):
        raise FileNotFoundError(f"there is no secret {name!r} yet: sudo uncode secret {name}")
    with open(path, encoding="utf-8") as fh:
        text = fh.read().strip("\r\n")
    good = text.isascii() and text.isprintable() and text != ""
    if why := broker.open_to_others(path) or ("others may read it" if os.stat(path).st_mode & 0o077 else "" if good else "it is not one line of plain ASCII"):
        raise PermissionError(f"the secret {name!r} cannot be used: {why}")
    hidden.add(text)
    return text


def clean(text):
    """The text without any secret: as it is, as JSON and an address write it, and in base64 wherever it begins there."""
    for s in sorted(hidden, key=len, reverse=True):
        codes = [base64.b64encode(bytes(n) + s.encode()).decode()[-(-n * 8 // 6):(n + len(s)) * 8 // 6] for n in range(3)]
        for form in (s, json.dumps(s)[1:-1], urllib.parse.quote(s, safe=""), *codes):
            text = text.replace(form, "[hidden]") if form == s or len(form) > 3 else text
    return text


def shown(raw, last=False):
    """The first or the last ANSWER characters, clean. Where raw was cut, a piece of a secret may stand: that edge goes."""
    text, edge = clean(raw.decode("utf-8", "replace")), 3 * max(map(len, hidden), default=0) if len(raw) >= ROOM else 0
    return text[edge:][-ANSWER:] if last else text[:max(0, len(text) - edge)][:ANSWER]


def judge(kind):
    """What the agent reads about a gap, and the test of what it writes there."""
    if isinstance(kind, tuple):
        low, high = kind
        return {"type": "integer", "minimum": low, "maximum": high}, lambda v: type(v) is int and low <= v <= high
    if isinstance(kind, dict):
        return {"type": "string", "enum": list(kind)}, lambda v: isinstance(v, str) and v in kind
    if isinstance(kind, int):  # line ends and tabs are text; what moves a cursor or ends a word early is not
        says, good = {"maxLength": kind}, lambda v: len(v) <= kind and all(c in "\n\t" or unicodedata.category(c) not in ("Cc", "Cs") for c in v)
    else:
        whole = re.compile(kind, re.ASCII)
        says, good = {"pattern": f"^(?:{kind})$", "maxLength": 200}, lambda v: len(v) <= 200 and v.isprintable() and whole.fullmatch(v) is not None
    return {"type": "string", **says}, lambda v: isinstance(v, str) and v.strip() != "" and good(v)


def filled(part, value_of, spell=None):
    """The same text, dict or list with its gaps filled. Without spell a text that is nothing but a gap becomes the value itself, so a number stays one."""
    if isinstance(part, dict):
        return {k: filled(v, value_of, spell) for k, v in part.items()}
    if not isinstance(part, str):
        return [filled(v, value_of, spell) for v in part] if isinstance(part, list) else part
    return value_of(part[1:-1]) if not spell and GAP.fullmatch(part) else GAP.sub(lambda m: (spell or str)(value_of(m[1])), part)


def tool(rule, about, args, template, act):
    """The entry for TOOLS. Every arg has its gap, so a person signs nothing that has no effect."""
    used, judges = set(), {name: judge(kind) for name, kind in args.items()}
    filled(template, used.add)
    if used != set(args):
        raise ValueError(f"the gaps are {sorted(used)}, and args has {sorted(args)}")

    def fits(given):
        """Asked before a person is, and again before it runs."""
        if not isinstance(given or {}, dict) or set(given or {}) != set(args):
            raise NotDone(f"it takes exactly these args: {', '.join(args) or 'none'}")
        for name, (says, good) in judges.items():
            if not good(given[name]):
                raise NotDone(f"{name} does not fit {json.dumps(says)}")

    def fn(given):
        fits(given)
        try:
            return act({name: kind[given[name]] if isinstance(kind, dict) else given[name] for name, kind in args.items()}.get)
        except Exception as err:
            known = isinstance(err, (NotDone, Unsure))
            raise (type(err) if known else Unsure)(clean(str(err) if known else f"{type(err).__name__}: {err}")) from None
    return {"fn": fn, "fits": fits, "rule": rule, "about": about, "args": {"type": "object", "required": list(args), "additionalProperties": False,
                                                             "properties": {name: says for name, (says, _) in judges.items()}}}


@contextlib.contextmanager
def line_to(host, port, tls):
    """A connection that is cut after SECONDS. It goes straight there: no proxy is asked."""
    with socket.create_connection((host, port), timeout=10) as raw, raw.dup() as same:  # `same` reaches it when TLS has taken raw over
        end = threading.Timer(SECONDS, lambda: same.shutdown(socket.SHUT_RDWR))
        end.start()
        try:
            with ssl.create_default_context().wrap_socket(raw, server_hostname=host) if tls else raw as sock:
                sock.settimeout(SECONDS)
                yield sock
        finally:
            end.cancel()


def api(about, method, address, headers=None, body=None, args=None, rule="ask"):
    """One call of one address, with a body in JSON. Gaps may stand in its path, its query and the body."""
    at = urllib.parse.urlsplit(address)
    host, where = at.hostname, (at.path or "/") + (f"?{at.query}" if at.query else "")
    if at.scheme != "https" or not host or "@" in at.netloc:
        raise ValueError("the address begins with https:// and a host, and a gap comes after the host")
    headers = {"User-Agent": "uncode", "Accept": "application/json", "Content-Type": "application/json", **(headers or {})}

    def act(value_of):
        target, asked = filled(where, value_of, lambda v: urllib.parse.quote(str(v), safe="")), False
        if {".", ".."} & set(target.split("?")[0].split("/")):
            raise NotDone("a value may not be . or .. in an address")
        try:
            with line_to(host, at.port or 443, True) as sock, contextlib.closing(http.client.HTTPSConnection(host, at.port)) as conn:
                conn.sock, conn.auto_open, asked = sock, 0, True
                conn.request(method, target, None if body is None else json.dumps(filled(body, value_of)).encode(), headers)
                answer = conn.getresponse()
                status, text = answer.status, shown(answer.read(ROOM))
        except (OSError, http.client.HTTPException) as err:
            raise (Unsure if asked else NotDone)(f"{host} {'was asked and gave no whole answer' if asked else 'was not reached'}: {type(err).__name__}: {err}") from None
        if not 200 <= status < 300:
            raise (NotDone if 400 <= status < 500 else Unsure)(f"{host} answered {status}{', which points elsewhere and is not followed' if status < 400 else ''}: {text}")
        return {"status": status, "answer": text}
    return tool(rule, about, args or {}, [where, body], act)


def mail(about, server, sender, password, to, user=None, port=465, text=5000, rule="ask"):
    """One mail to one receiver, whom `to` allows. Port 465 speaks TLS from the start; any other must offer STARTTLS before the password is said."""
    def act(value_of):
        if not re.fullmatch(r"[\w+'=-]+(\.[\w+'=-]+)*@[a-z0-9-]+(\.[a-z0-9-]+)+", value_of("to"), re.ASCII | re.IGNORECASE):
            raise NotDone("`to` is one plain address, name@domain")
        m, sending = email.message.EmailMessage(policy=email.policy.SMTP.clone(cte_type="7bit")), False
        m["From"], m["To"], m["Subject"], m["Date"] = sender, value_of("to"), value_of("subject"), email.utils.formatdate()
        m["Message-ID"] = email.utils.make_msgid(domain=sender.split("@")[1])
        m.set_content(value_of("text"))
        try:
            with line_to(server, port, port == 465) as sock, contextlib.closing(smtplib.SMTP(local_hostname="localhost")) as s:
                s.sock, s._host = sock, server
                s.getreply()
                if port != 465:
                    s.starttls(context=ssl.create_default_context())
                s.login(user or sender, password)
                sending = True
                s.sendmail(sender, [value_of("to")], m.as_bytes())
                with contextlib.suppress(OSError, smtplib.SMTPException): s.quit()  # it was taken for delivery, whatever is said now
        except (OSError, smtplib.SMTPException) as err:
            no = not sending or isinstance(err, (smtplib.SMTPResponseException, smtplib.SMTPRecipientsRefused))
            raise (NotDone if no else Unsure)(f"{server}: {type(err).__name__}: {err}") from None
        return {"taken_by": server, "message_id": m["Message-ID"]}
    # a subject with =? in it could stand there encoded: the person would sign one text and the receiver read another
    return tool(rule, about, {"to": to, "subject": "((?!=\\?).)+", "text": text}, ["{to}", "{subject}", "{text}"], act)


def run(about, words, args=None, env=None, seconds=120, rule="ask"):
    """One program of this machine, without a shell, as the broker's own user. env is the place for a password: the program gets no other variable of the broker's."""
    env = {"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8", **(env or {})}
    if not words[0].startswith("/") or not os.access(words[0], os.X_OK) or any(s in word for s in hidden for word in words):
        raise ValueError("write the full path of a program that is there, then each option. A secret goes into env: every user can read the options")
    for path in (p.split("{")[0] for word in words for p in (word, word.partition("=")[2]) if p.startswith("/")):
        while not os.path.lexists(path):
            path = os.path.dirname(path)  # it is not there yet: who could put it there?
        if why := broker.open_to_others(path) if os.path.isfile(path) or os.path.isdir(path) else "":
            raise PermissionError(f"the agent could put something else at {path}, and it would run with the broker's rights: {why}")

    def act(value_of):
        said, until, full = b"", time.monotonic() + seconds, filled(words, value_of, str)
        if any(GAP.match(word) and done.startswith("-") for word, done in zip(words, full)):
            raise NotDone("a value may not begin with -, or the program could take it for an option")
        p = subprocess.Popen(full, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env, cwd="/", start_new_session=True)
        with p.stdout:
            more = b"?"
            while more and time.monotonic() < until:
                if select.select([p.stdout], [], [], 0.1)[0]:
                    more = os.read(p.stdout.fileno(), ROOM)
                    said = (said + more)[-ROOM:]
                elif p.poll() is not None:
                    break  # what the program left behind holds the line: it is not waited for
        try:
            code = p.wait(max(0.1, until - time.monotonic()))
        except subprocess.TimeoutExpired:
            os.killpg(p.pid, signal.SIGKILL)
            code = f"a kill after {seconds} seconds ({p.wait()})"
        if code:
            raise Unsure(f"{words[0]} ended with {code}. It said: {shown(said, True)[-180:]}")
        return {"exit": 0, "said": shown(said, True)}
    return tool(rule, about, args or {}, words, act)

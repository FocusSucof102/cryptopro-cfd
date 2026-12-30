import sys; sys.path.insert(0,"/data/data/com.termux/files/home")
from scenes_3d import render_btc, render_genesis, render_loty
#!/usr/bin/env python3
import ast, os, sys, time, socket, shutil, argparse
sys.path.insert(0, os.path.expanduser("~"))
from scenes_3d import render_btc, render_genesis, render_loty

def collect_py(root):
    files = []
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if not d.startswith(".") and d not in ("__pycache__", "archive") and "backup" not in d]
        for fn in sorted(fns):
            if fn.endswith(".py") and fn not in ("audit_block.py", "scenes_3d.py"):
                fp = os.path.join(dp, fn)
                files.append((fp, os.path.relpath(fp, root)))
    return files

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--name", default="PROJEKT")
    p.add_argument("--port", type=int, default=0)
    p.add_argument("--files", default="")
    p.add_argument("--env", default="GEMINI_API_KEY")
    p.add_argument("--theme", default="default")
    args = p.parse_args()

    root = os.getcwd()
    all_py = collect_py(root)
    total = max(len(all_py), 1)
    ok_files, ast_errs = [], []
    cols = shutil.get_terminal_size((50, 24)).columns
    bar_w = max(20, min(cols - 16, 30))

    sys.stdout.write("\033[?25l\033[2J\033[H")
    sys.stdout.flush()
    try:
        for idx, (fp, rel) in enumerate(all_py, 1):
            try:
                with open(fp, "r", encoding="utf-8", errors="ignore") as f:
                    ast.parse(f.read(), filename=fp)
                ok_files.append(rel)
            except SyntaxError as e:
                ast_errs.append(f"AST SyntaxError w {rel}:{e.lineno} -> {e.msg}")

            pct = int((idx / total) * 100)
            bar = "█" * int((idx / total) * bar_w) + "░" * (bar_w - int((idx / total) * bar_w))
            art = render_btc(idx, cols) if args.theme == "crypto" else (render_loty(pct, cols) if args.theme == "loty" else render_genesis(idx, cols))
            out = ["\033[H", f"\033[1;37m=== {args.name} ===\033[K\n"] + [f"{l}\033[K\n" for l in art] + [f"\033[1;32m[{bar}]\033[0m {idx}/{total} ({pct:3d}%)\033[K\n", f"\033[0;37mModul: \033[1;33m{rel}\033[0m\033[K\n"]
            sys.stdout.write("".join(out))
            sys.stdout.flush()
            time.sleep(0.045)
    finally:
        sys.stdout.write("\033[?25h")
        sys.stdout.flush()

    missing = [f"Brak pliku: {x.strip()}" for x in args.files.split(",") if x.strip() and not os.path.exists(os.path.join(root, x.strip()))]
    missing += [f"Brak ENV: {x.strip()}" for x in args.env.split(",") if x.strip() and not os.environ.get(x.strip())]
    s = socket.socket(); s.settimeout(0.4)
    port_ok = (args.port > 0 and s.connect_ex(("127.0.0.1", args.port)) == 0)
    s.close()

    all_issues = ast_errs + missing
    w = max(36, min(cols - 2, 46))
    b = "=" * w
    ptxt = f" | Port {args.port}: {'OPEN' if port_ok else 'READY'}" if args.port else ""
    print("")
    if not all_issues:
        print(f"\033[1;32m+{b}+\n|{(' AUDYT [' + args.name + ']: ZERO BLEDOW! ').ljust(w)}|\n+{b}+\n|{(' Moduly: ' + str(len(ok_files)) + '/' + str(len(all_py)) + ' OK' + ptxt + ' ').ljust(w)}|\n+{b}+\033[0m")
    else:
        print(f"\033[1;31m=== AUDYT [{args.name}]: BLEDY ({len(all_issues)}) ===\033[0m")
        for iss in all_issues:
            print(f"  [BLAD] {iss}")

    print("\033[1;36m--- ZALADOWANE MODULY ---\033[0m")
    cw = max(22, (cols - 2) // 2)
    items = [f"[OK] {m}" for m in ok_files]
    for i in range(0, len(items), 2):
        print(f"{items[i][:cw-1].ljust(cw)}{items[i+1][:cw-1] if i+1 < len(items) else ''}")

if __name__ == "__main__":
    main()



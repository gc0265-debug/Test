"""Crea un unico file HTML (app + libreria SheetJS incorporata) da aprire con doppio clic, anche offline.
Uso: python3 crea-file-unico.py [percorso_uscita]"""
import sys, pathlib
qui = pathlib.Path(__file__).parent
html = (qui / 'index.html').read_text(encoding='utf-8')
lib = (qui / 'vendor' / 'xlsx.full.min.js').read_text(encoding='utf-8').replace('</script', '<\\/script')
tag = '<script src="vendor/xlsx.full.min.js"></script>'
assert tag in html
out = html.replace(tag, '<script>' + lib + '</script>', 1)
dest = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else qui / 'Perimetro-commessa.html'
dest.write_text(out, encoding='utf-8')
print(dest, len(out))

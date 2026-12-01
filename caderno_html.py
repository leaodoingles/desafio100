"""Caderno de Revisão D100 (visual do Caderno de Implementação): JSON -> HTML -> PDF.
Uso: python3 caderno_html.py dados.json saida.pdf
Baixa sozinho as fontes (Outfit, Plus Jakarta Sans) e o leão do repositório do D100 no GitHub.
Renderiza com Chrome/Chromium se houver; senão, com WeasyPrint (pip install weasyprint --break-system-packages)."""
import difflib, json, os, re, shutil, subprocess, sys, tempfile, urllib.request
from html import escape as esc

PASTA = os.path.join(tempfile.gettempdir(), 'caderno_d100_assets')
ARQ = {
    'outfit.ttf': 'https://raw.githubusercontent.com/google/fonts/main/ofl/outfit/Outfit%5Bwght%5D.ttf',
    'jakarta.ttf': 'https://raw.githubusercontent.com/google/fonts/main/ofl/plusjakartasans/PlusJakartaSans%5Bwght%5D.ttf',
    'lion.png': 'https://raw.githubusercontent.com/leaodoingles/desafio100/main/lion.png',
    'lion-foguete.png': 'https://raw.githubusercontent.com/leaodoingles/desafio100/main/lion-foguete.png',
}

def assets():
    os.makedirs(PASTA, exist_ok=True)
    for nome, url in ARQ.items():
        caminho = os.path.join(PASTA, nome)
        if not os.path.exists(caminho):
            try: urllib.request.urlretrieve(url, caminho)
            except Exception as e: print(f'aviso: não baixei {nome} ({e}); sigo sem ele')
    return {n: 'file://' + os.path.join(PASTA, n) for n in ARQ if os.path.exists(os.path.join(PASTA, n))}

CSS = """
@font-face { font-family: Outfit; src: url('{outfit}'); font-weight: 100 900; }
@font-face { font-family: Jakarta; src: url('{jakarta}'); font-weight: 200 800; }
@page { size: A4; margin: 20mm 16mm 18mm;
  @bottom-left { content: "Leão do Inglês · @leaodoingles"; font: 500 8pt Jakarta, sans-serif; color: #8b84a3; }
  @bottom-right { content: counter(page, decimal-leading-zero); font: 800 9pt Outfit, sans-serif; color: #1f1b2e; } }
@page capa { margin: 0; @bottom-left { content: none; } @bottom-right { content: none; } }
* { box-sizing: border-box; }
body { margin: 0; font: 400 10.5pt/1.55 Jakarta, sans-serif; color: #1f1b2e; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
.capa { page: capa; height: 297mm; padding: 26mm 18mm 18mm; color: #fff; position: relative; overflow: hidden;
  background: linear-gradient(160deg, #120a24 0%, #2a1458 55%, #4c1d95 100%); }
.capa .marca { font: 700 9pt Jakarta; letter-spacing: .12em; text-transform: uppercase; color: #c4b5fd; }
.capa .kicker { margin-top: 40mm; font: 800 13pt Outfit; color: #fbbf24; letter-spacing: .04em; }
.capa h1 { font: 800 46pt/1.02 Outfit; margin: 4mm 0 6mm; }
.capa .nome { font: 700 20pt Outfit; }
.capa .datas { color: #d6ccff; margin-top: 2mm; }
.capa .chips { position: absolute; left: 18mm; bottom: 30mm; display: flex; gap: 8mm; font: 400 10pt Jakarta; color: #d6ccff; }
.capa .chips b { font: 800 18pt Outfit; color: #fff; margin-right: 1.5mm; }
.capa .lema { position: absolute; left: 18mm; bottom: 16mm; font: 700 11pt Outfit; color: #fbbf24; }
.capa img { position: absolute; right: 10mm; top: 62mm; width: 78mm; }
.topo { font: 800 8pt Jakarta; letter-spacing: .08em; color: #1f1b2e; margin-bottom: 7mm; }
.topo span { color: #6d28d9; } .topo i { font-style: normal; color: #b8b0cc; margin: 0 2mm; }
.sec { break-before: page; }
.kick { font: 800 8.5pt Jakarta; letter-spacing: .1em; text-transform: uppercase; color: #7c3aed; }
h2 { font: 800 24pt/1.1 Outfit; margin: 1mm 0 3mm; }
.sub { color: #6b6585; margin-bottom: 6mm; }
.card { border: 1.2px solid #e4dcfb; border-radius: 4mm; padding: 4.5mm 5mm; margin-bottom: 4mm; break-inside: avoid; background: #fff; }
.card.lilas { background: #f5f1ff; border-color: #e4dcfb; }
.card.ouro { border-left: 4px solid #f59e0b; background: #fffbeb; border-color: #fde68a; }
.card.escuro { background: linear-gradient(150deg, #1d1236, #3b1d78); color: #fff; border: 0; }
.card h3 { font: 800 12.5pt Outfit; margin: 0 0 1.5mm; }
.duas { display: flex; gap: 4mm; } .duas > .card { flex: 1; }
.rot { font: 800 7.5pt Jakarta; letter-spacing: .08em; text-transform: uppercase; color: #8b84a3; margin-bottom: 1mm; }
.dia { display: flex; align-items: baseline; gap: 3mm; margin: 6mm 0 3mm; break-after: avoid; }
.dia .n { font: 900 30pt/1 Outfit; color: #6d28d9; }
.dia .t { font: 800 13pt Outfit; } .dia .t small { display: block; font: 800 7.5pt Jakarta; letter-spacing: .1em; color: #7c3aed; text-transform: uppercase; }
.frase .orig { color: #8b84a3; }
.frase .lap { font: 700 12pt/1.4 Outfit; color: #5b21b6; margin-top: 1.5mm; }
.frase .nota { font-size: 9.5pt; margin-top: 1.5mm; color: #3f3a52; }
.frase .ok { display: inline-block; margin-top: 1.5mm; font: 700 8.5pt Jakarta; color: #047857; background: #d1fae5; border-radius: 99px; padding: .6mm 3mm; }
table.chave { width: 100%; border-collapse: separate; border-spacing: 0 2mm; }
table.chave td { background: #f5f1ff; padding: 3mm 3.5mm; vertical-align: middle; }
table.chave td:first-child { border-radius: 3mm 0 0 3mm; } table.chave td:last-child { border-radius: 0 3mm 3mm 0; }
table.chave .en { font: 700 11pt Outfit; } table.chave .pt { font-size: 9pt; color: #6b6585; }
table.chave th { font: 800 7.5pt Jakarta; color: #7c3aed; letter-spacing: .06em; text-align: center; }
table.chave th:first-child { text-align: left; }
.bola { width: 5.5mm; height: 5.5mm; border: 1.5px solid #c4b5fd; border-radius: 50%; margin: auto; background: #fff; }
.passo { display: flex; gap: 4mm; align-items: flex-start; }
.passo .num { flex: 0 0 8mm; height: 8mm; border-radius: 50%; background: #6d28d9; color: #fff; font: 800 11pt/8mm Outfit; text-align: center; }
.agenda { display: flex; gap: 3mm; margin-top: 3mm; }
.agenda div { flex: 1; text-align: center; border-radius: 3mm; background: #f5f1ff; padding: 3mm 0; font: 800 13pt Outfit; color: #5b21b6; }
.agenda small { display: block; font: 600 7.5pt Jakarta; color: #8b84a3; }
table.ofertas { width: 100%; border-collapse: collapse; margin-top: 2mm; }
table.ofertas td { padding: 2.2mm 0; border-bottom: 1px solid rgba(255,255,255,.15); }
table.ofertas td:last-child { text-align: right; font-weight: 700; color: #fde68a; }
.leao { float: right; width: 38mm; margin: -8mm 0 0 4mm; }
table.lapid { width: 100%; border-collapse: collapse; margin-bottom: 2mm; }
table.lapid td { padding: 2.4mm 3mm; vertical-align: top; border-bottom: 1px solid #ece6fb; break-inside: avoid; }
table.lapid td.o { width: 44%; color: #8b84a3; font-size: 9.5pt; }
table.lapid td.l { font: 700 10.5pt/1.4 Outfit; color: #5b21b6; }
table.lapid td.l .nota { font: 400 8.5pt/1.4 Jakarta; color: #3f3a52; margin-top: .8mm; }
table.lapid td.l .ok { display: inline-block; margin-left: 2mm; font: 700 7.5pt Jakarta; color: #047857; background: #d1fae5; border-radius: 99px; padding: .3mm 2.4mm; }
.ex { margin-bottom: 7mm; break-inside: avoid; }
.ex .item { display: flex; gap: 3mm; align-items: baseline; padding: 2.6mm 0; border-bottom: 1px dashed #d8ccf5; }
.ex .item b { font: 800 10pt Outfit; color: #6d28d9; min-width: 5mm; }
.ex .linha { flex: 1; border-bottom: 1px solid #c4b5fd; height: 6mm; }
.ex .q { font-size: 10pt; } .ex .exemplo { font-size: 8.5pt; color: #8b84a3; }
.gab { font-size: 9.5pt; columns: 2; column-gap: 8mm; } .gab div { break-inside: avoid; margin-bottom: 1.5mm; }
"""

def lacuna(orig, lap):
    """Frase lapidada com uma lacuna no trecho que mudou (até 4 palavras). Devolve (frase, resposta) ou None."""
    a, b = orig.split(), lap.split()
    limpa = lambda w: w.lower().strip('.,!?;:"\'')
    sm = difflib.SequenceMatcher(a=[limpa(w) for w in a], b=[limpa(w) for w in b])
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag in ('replace', 'insert') and 1 <= j2 - j1 <= 4 and j2 - j1 < len(b):
            trecho = ' '.join(b[j1:j2])
            fim = re.search(r'[.,!?;:]*$', trecho).group(0)
            return ' '.join(b[:j1] + ['_____' + fim] + b[j2:]), (trecho[:len(trecho) - len(fim)] if fim else trecho)
    return None

def revisao_ativa(d, topo):
    """Exercícios A (português → inglês), B (complete a parte lapidada) e C (crie a sua), 5 itens cada, com gabarito."""
    A = d['chave'][:5]
    B = []
    for rodada in range(10):  # espalha pelos dias: uma frase de cada dia por rodada
        for dia in d['dias']:
            mudou = [f for f in dia['frases'] if f['original'].strip() != f['lapidada'].strip()]
            if len(B) < 5 and rodada < len(mudou):
                r = lacuna(mudou[rodada]['original'], mudou[rodada]['lapidada'])
                if r: B.append(r)
    C = d.get('estruturas', [])[:5]
    h3 = lambda t: f'<h3 style="font:800 13pt Outfit;margin:0 0 1mm">{t}</h3>'
    h = [f'<section class="sec">{topo("Revisão ativa")}<div class="kick">Hora de praticar</div><h2>Revisão ativa</h2>'
         '<p class="sub">Tire as frases da cabeça, não só do papel. Faça um exercício por vez, sem pressa. O gabarito está no fim.</p>']
    h.append('<div class="ex">' + h3('A · Do português para o inglês') +
             '<div class="exemplo">Leia em português, diga em voz alta em inglês e depois escreva.</div>' +
             ''.join(f'<div class="item"><b>{i}</b><span class="q">{esc(k["pt"])}</span><span class="linha"></span></div>' for i, k in enumerate(A, 1)) + '</div>')
    if B:
        h.append('<div class="ex">' + h3('B · Complete a parte lapidada') +
                 '<div class="exemplo">Frases suas, na versão lapidada. Complete o espaço com o trecho que deixou a frase mais natural.</div>' +
                 ''.join(f'<div class="item"><b>{i}</b><span class="q">{esc(f)}</span></div>' for i, (f, _) in enumerate(B, 1)) + '</div>')
    if C:
        h.append('<div class="ex">' + h3('C · Crie a sua') +
                 '<div class="exemplo">Use cada estrutura para falar da sua semana. Não existe resposta certa: vale o que for verdade pra você.</div>' +
                 ''.join(f'<div class="item"><b>{i}</b><span class="q"><b style="color:#1f1b2e">{esc(e["estrutura"])}</b>'
                         f'<span class="exemplo"> · ex.: {esc(e.get("exemplo", ""))}</span></span><span class="linha"></span></div>' for i, e in enumerate(C, 1)) + '</div>')
    h.append('<div class="card lilas"><div class="rot">Gabarito</div><div class="gab">' +
             ''.join(f'<div><b>A{i}</b> {esc(k["en"])}</div>' for i, k in enumerate(A, 1)) +
             ''.join(f'<div><b>B{i}</b> {esc(r)}</div>' for i, (_, r) in enumerate(B, 1)) + '</div></div></section>')
    return ''.join(h)

def card(conteudo, cls=''):
    return f'<div class="card {cls}">{conteudo}</div>'

def montar(d, a):
    j, p = d['jornada'], d['proximo']
    topo = lambda sec: f'<div class="topo"><span>D100</span><i>|</i>CADERNO DE REVISÃO<i>·</i>{esc(sec)}</div>'
    h = [f'<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><style>{CSS.replace("{outfit}", a.get("outfit.ttf", "")).replace("{jakarta}", a.get("jakarta.ttf", ""))}</style></head><body>']
    # 1. Capa
    h.append(f'''<section class="capa"><div class="marca">Leão do Inglês · @leaodoingles</div>
      <div class="kicker">D100 · Desafio 100</div><h1>Caderno<br>de Revisão</h1>
      <div class="nome">{esc(d["aluno"])}</div><div class="datas">{esc(d["inicio"])} a {esc(d["fim"])}</div>
      {f'<img src="{a["lion-foguete.png"]}">' if "lion-foguete.png" in a else ""}
      <div class="chips"><span><b>14</b>dias</span><span><b>{esc(str(d.get("total_frases", "")))}</b>frases suas</span><span><b>1</b>desafio concluído</span></div>
      <div class="lema">Comunicação primeiro. Refinamento depois.</div></section>''')
    # 2. Jornada
    h.append(f'<section class="sec">{topo("Sua jornada")}')
    if 'lion.png' in a: h.append(f'<img class="leao" src="{a["lion.png"]}">')
    h.append(f'<div class="kick">Sua jornada</div><h2>De onde você partiu<br>e onde chegou</h2>')
    if j.get('abertura'): h.append(f'<p class="sub">{esc(j["abertura"])}</p>')
    h.append(f'<div class="duas">{card("<div class=rot>No começo</div>" + esc(j["partida"]), "lilas")}'
             f'{card("<div class=rot>Depois dos 14 dias</div>" + esc(j["chegada"]), "lilas")}</div>')
    if j.get('meta'): h.append(card(f'<h3>Sua meta</h3>{esc(j["meta"])}'))
    if j.get('destaque'): h.append(card(f'<div class="rot">Nas suas palavras</div><b>“{esc(j["destaque"])}”</b>', 'ouro'))
    h.append('</section>')
    # 3. Frases lapidadas
    h.append(f'<section class="sec">{topo("Frases lapidadas")}<div class="kick">Lapidando o seu inglês</div><h2>Suas frases lapidadas</h2>'
             '<p class="sub">Todas as suas frases dos 14 dias. Cada uma já comunicava; ao lado, a versão lapidada, para soar ainda mais natural.</p>')
    for dia in d['dias']:
        h.append(f'<div class="dia"><div class="n">{int(dia["dia"]):02d}</div><div class="t"><small>Dia {int(dia["dia"])}</small>{esc(dia.get("tema", ""))}</div></div>')
        linhas = []
        for f in dia['frases']:
            if f['original'].strip() == f['lapidada'].strip():
                linhas.append(f'<tr><td class="o">{esc(f["original"])}</td><td class="l">{esc(f["original"])}<span class="ok">✓ Já estava ótima!</span></td></tr>')
            else:
                linhas.append(f'<tr><td class="o">{esc(f["original"])}</td><td class="l">→ {esc(f["lapidada"])}' +
                              (f'<div class="nota">{esc(f["nota"])}</div>' if f.get('nota') else '') + '</td></tr>')
        h.append('<table class="lapid"><tr><td class="o" style="font:800 7.5pt Jakarta;letter-spacing:.08em">VOCÊ ESCREVEU</td>'
                 '<td class="l" style="font:800 7.5pt Jakarta;letter-spacing:.08em;color:#7c3aed">VERSÃO LAPIDADA</td></tr>' + ''.join(linhas) + '</table>')
    h.append('</section>')
    # 4. Frases-chave
    linhas = ''.join(f'<tr><td><div class="en">{esc(k["en"])}</div><div class="pt">{esc(k["pt"])}</div></td>' + '<td><div class="bola"></div></td>' * 5 + '</tr>' for k in d['chave'])
    h.append(f'<section class="sec">{topo("Frases-chave")}<div class="kick">Para revisar</div><h2>Suas frases-chave</h2>'
             '<p class="sub">As frases mais úteis do seu dia a dia. Pinte uma bolinha cada vez que revisar.</p>'
             f'<table class="chave"><tr><th>Frase</th><th>D1</th><th>D3</th><th>D7</th><th>D14</th><th>D30</th></tr>{linhas}</table></section>')
    # 5. Seus bônus
    h.append(revisao_ativa(d, topo))
    if d.get('bonus'):
        h.append(f'<section class="sec">{topo("Seus bônus")}<div class="kick">Presente de conclusão</div><h2>Seus bônus</h2>'
                 '<p class="sub">Você concluiu o D100 do começo ao fim. Isto aqui é seu:</p>')
        for b in d['bonus']:
            h.append(card(f'<h3>{esc(b["titulo"])}</h3>{esc(b["texto"])}' + (f'<div class="rot" style="margin-top:2mm">Como acessar</div>{esc(b["acesso"])}' if b.get('acesso') else ''), 'lilas'))
        h.append('</section>')
    # 6. Como revisar
    passos = d.get('como_revisar') or [
        'Leia cada frase-chave em voz alta, devagar, como se estivesse contando algo da sua vida.',
        'Cubra o inglês e tente dizer a frase olhando só o português. Errou? Tudo bem: olhe e diga de novo.',
        'Troque uma palavra e crie uma frase nova sobre o seu dia. É assim que a frase vira sua.',
        'Faça o exercício da Revisão ativa indicado para o dia (veja abaixo) e confira no gabarito.',
        'Pinte a bolinha do dia na página das frases-chave e pare. Amanhã tem mais.']
    h.append(f'<section class="sec">{topo("Como revisar")}<div class="kick">5 minutos por dia</div><h2>Como revisar</h2><p class="sub">Sem pressa e sem caçar erro.</p>')
    for i, s in enumerate(passos, 1):
        h.append(card(f'<div class="passo"><div class="num">{i}</div><div>{esc(s)}</div></div>'))
    h.append('<h3 style="font:800 13pt Outfit;margin:6mm 0 0">Quando revisar</h3><div class="agenda">' +
             ''.join(f'<div>{x}<small>{y}</small></div>' for x, y in (('D1', 'exercício A'), ('D3', 'exercício B'), ('D7', 'exercício C'), ('D14', 'A sem gabarito'), ('D30', 'A, B e C'))) +
             '</div><p class="sub" style="margin-top:3mm">Cada revisão fica mais fácil que a anterior: é o sinal de que as frases estão ficando com você.</p></section>')
    # 7. Próximo passo
    of = ''.join(f'<tr><td>{esc(o["plano"])}</td><td>{esc(o["desconto"])}</td></tr>' for o in p.get('ofertas', []))
    h.append(f'<section class="sec">{topo("Próximo passo")}<div class="kick">E agora?</div><h2>Seu próximo passo</h2><p class="sub">{esc(p["texto"])}</p>')
    if of or p.get('oferta'):
        h.append(card(f'<h3>{esc(p.get("titulo_oferta", "Seu desconto de conclusão"))}</h3>' + (f'<div>{esc(p["oferta"])}</div>' if p.get('oferta') else '') +
                      (f'<table class="ofertas">{of}</table>' if of else '') + (f'<div style="margin-top:3mm;font-size:9pt;color:#d6ccff">{esc(p["condicoes"])}</div>' if p.get('condicoes') else ''), 'escuro'))
    if p.get('contato'): h.append(card(f'<b>{esc(p["contato"])}</b>', 'ouro'))
    h.append('<p style="font:800 13pt Outfit;color:#6d28d9;text-align:center;margin-top:12mm">Comunicação primeiro. Refinamento depois. 🦁</p></section></body></html>')
    return ''.join(h)

def renderizar(html, saida):
    with tempfile.NamedTemporaryFile('w', suffix='.html', delete=False, encoding='utf-8') as f:
        f.write(html); caminho = f.name
    chrome = next((c for c in ('google-chrome', 'chromium', 'chromium-browser') if shutil.which(c)), None)
    if chrome:
        subprocess.run([chrome, '--headless=new', '--no-sandbox', '--disable-gpu', '--no-pdf-header-footer', '--allow-file-access-from-files',
                        f'--print-to-pdf={os.path.abspath(saida)}', 'file://' + caminho], check=True, capture_output=True, timeout=120)
    else:
        import weasyprint
        weasyprint.HTML(filename=caminho).write_pdf(saida)

if __name__ == '__main__':
    dados = json.load(open(sys.argv[1], encoding='utf-8'))
    renderizar(montar(dados, assets()), sys.argv[2])
    print('ok:', sys.argv[2])

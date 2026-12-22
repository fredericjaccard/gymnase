#!/usr/bin/env python3
"""Générer le catalogue du gymnase, prévisualiser et ajouter des activités."""
import argparse
from html import escape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile
import unicodedata
import webbrowser
from urllib.parse import urlsplit

from portail.statistiques import Compteurs, serveur


ROOT = Path(__file__).resolve().parent
CAT = ROOT / "portail" / "catalogue"
ACTIVITES = ROOT / "activites"
UI = ROOT / "portail" / "interface"
SLUG = re.compile(r"[a-z0-9]+(?:[_-][a-z0-9]+)*")
FAVICON = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='14' fill='%2320241F'/%3E%3Ctext x='32' y='43' font-family='Arial,sans-serif' font-size='28' font-weight='bold' fill='%23FFFFFF' text-anchor='middle'%3EFJ%3C/text%3E%3C/svg%3E"


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as err:
        raise ValueError(f"{path.name} : {err}") from err


def js_data(value):
    return json.dumps(value, ensure_ascii=False, separators=(",",":")).replace("<","\\u003c").replace("\u2028","\\u2028").replace("\u2029","\\u2029")


def check(condition, message):
    if not condition:
        raise ValueError(message)


def localized(value, where):
    check(isinstance(value,dict) and all(isinstance(value.get(k),str) and value[k].strip() for k in ("fr","en")), f"{where} : une formulation française et anglaise est nécessaire")


def validate_card(card, themes, program):
    check(isinstance(card,dict), "Fiche illisible")
    ident = card.get("id","")
    check(isinstance(ident,str) and SLUG.fullmatch(ident), f"Identifiant invalide : {ident}")
    name = card.get("file","")
    check(isinstance(name,str) and name.endswith(".html") and SLUG.fullmatch(name[:-5]), f"{ident} : adresse HTML non valide")
    check(name not in {"index.html","404.html"} | {t+".html" for t in themes}, f"{ident} : adresse réservée au portail")
    theme = card.get("theme")
    check(theme in themes and card.get("sub") in themes[theme]["subthemes"],f"{ident} : thème ou sous-thème inconnu")
    if "emoji" in card:
        check(isinstance(card["emoji"], str) and card["emoji"].strip(), f"{ident} : émoji vide ou invalide")
    for field in ("title","description","goal","success"):
        localized(card.get(field),f"{ident} / {field}")
    codes=card.get("objectives")
    check(isinstance(codes,list) and codes and all(isinstance(k,str) and k in program["objectives"] for k in codes),f"{ident} : objectif inconnu ou absent")
    keywords=card.get("keywords",{})
    check(isinstance(keywords,dict) and all(isinstance(keywords.get(l),list) and all(isinstance(k,str) and k for k in keywords[l]) for l in ("fr","en")),f"{ident} : mots-clés attendus dans les deux langues")


def source_path(card):
    if "/" in card["file"]:
        return ROOT/"public"/card["file"]
    full=ACTIVITES/card["id"]/"activite.html"
    return full if full.is_file() else ACTIVITES/card["file"]


def load_data():
    themes, program, config = (read_json(CAT/n) for n in ("themes.json","programme.json","site.json"))
    for k,t in themes.items():
        check(SLUG.fullmatch(k),f"Thème non valide : {k}")
        localized(t.get("title"),k)
        if "emoji" in t:
            check(isinstance(t["emoji"], str) and t["emoji"].strip(), f"{k} : émoji de thème vide ou invalide")
        if "colors" in t:
            colors = t["colors"]
            valid = isinstance(colors, dict) and all(
                isinstance(colors.get(key), str) and re.fullmatch(r"#[0-9a-fA-F]{6}", colors[key])
                for key in ("background", "border", "text")
            )
            check(valid, f"{k} : trois couleurs #RRGGBB attendues (background, border, text)")
        for sub,label in t["subthemes"].items():
            check(SLUG.fullmatch(sub),f"Sous-thème non valide : {sub}")
            localized(label,sub)
    for k,o in program["objectives"].items():
        localized(o["title"],k)
        check(all(c in program["courses"] for c in o["courses"]),f"{k} : cours inconnu")
        check(all(r in program["references"] for r in o["references"]),f"{k} : référence inconnue")
    for ref in program["references"].values():
        check(ref["source"] in program["sources"],"Source de programme inconnue")
    api=config.get("stats_url","")
    check(not api or (urlsplit(api).scheme=="https" and urlsplit(api).netloc and not urlsplit(api).query and not urlsplit(api).fragment),"stats_url doit être une adresse de service HTTPS")
    entries=[]
    for folder in sorted(ACTIVITES.iterdir()):
        if not folder.is_dir() or folder.name.startswith("."):
            continue
        source=folder/"activite.html"
        fiche=folder/"fiche.json"
        check(source.is_file(),f"{folder.name} : activite.html absent")
        card=read_json(fiche) if fiche.is_file() else embedded_card(source.read_text(encoding="utf-8-sig"))
        check(card is not None,f"{folder.name} : ajoutez fiche.json ou une fiche embarquée au HTML")
        entries.append((folder.name,card,None))
    # Un HTML déposé seul avec sa fiche embarquée est également découvert.
    for source in sorted(ACTIVITES.glob("*.html")):
        card=embedded_card(source.read_text(encoding="utf-8-sig"))
        check(card is not None,f"{source.name} : intégrez la fiche au HTML ou utilisez ajouter avec --fiche")
        check(card.get("file")==source.name,f"{source.name} : adresse de la fiche différente du nom du fichier")
        entries.append((card.get("id"),card,None))
    # Un parcours autonome est déjà prêt à servir dans public/<dossier>/.
    # Le manifeste fixe l’ordre des cartes. Le sommaire reste hors du catalogue.
    for theme,settings in themes.items():
        if "overview" not in settings:
            continue
        overview=settings["overview"]
        folder=overview["folder"]
        check(SLUG.fullmatch(folder),f"{theme} : dossier de parcours invalide")
        for key in ("label","intro"):
            localized(overview[key],f"{theme} / {key}")
        check((ROOT/"public"/folder/"index.html").is_file(),f"{theme} : sommaire introuvable")
        manifest=read_json(CAT/(folder+".json"))
        check(isinstance(manifest,list) and manifest,f"{theme} : parcours vide")
        for item in manifest:
            check(item.get("theme")==theme,f"{theme} : thème de carte incorrect")
            entries.append((item.get("id"),item,folder))
    cards=[]; files=set(); ids=set()
    for storage_id,card,folder in entries:
        validate_card(card,themes,program)
        if folder:
            card["file"]=folder+"/"+card["file"]
        ident, filename=card["id"],card["file"]
        check(ident==storage_id and ident not in ids and filename not in files,f"{storage_id} : identifiant ou adresse en double")
        check(source_path(card).is_file(),f"{filename} : HTML introuvable")
        courses=program["course_overrides"].get(ident)
        if courses is None:
            courses={c for k in card["objectives"] for c in program["objectives"][k]["courses"]}
        check(courses and all(c in program["courses"] for c in courses), f"{ident} : parcours inconnu")
        card["courses"]=[c for c in program["courses"] if c in courses]
        card.setdefault("emoji", themes[card["theme"]].get("emoji", "📘"))
        ids.add(ident); files.add(filename); cards.append(card)
    check(set(program["course_overrides"])<=ids,"Une affectation de cours vise une activité inconnue")
    check(set(config["highlights"])<=ids,"La sélection du catalogue contient une activité inconnue")
    # Les rubriques et les activités du registre doivent toujours produire une page.
    public=files|{t+".html" for t in themes}|{"index.html","404.html"}
    historical=set((CAT/"routes-v46.txt").read_text(encoding="utf-8").splitlines())
    check(historical<=public,"Adresses historiques absentes : "+", ".join(sorted(historical-public)))
    return cards,themes,program,config


def interface(name):
    return (UI/name).read_text(encoding="utf-8")


def insert_before_last(html, tag, content, name):
    matches=list(re.finditer(re.escape(tag),html,re.I))
    check(matches,f"{name} : balise {tag} absente")
    pos=matches[-1].start()
    return html[:pos]+content+"\n"+html[pos:]


def activity_html(card,program,config,styles,common,activity_js):
    html=source_path(card).read_text(encoding="utf-8-sig")
    check(not re.search(r'<style\b[^>]*\sdata-fj-theme\b',html,re.I),f"{card['file']} : remplacez l’export par le HTML source")
    refs=list(dict.fromkeys(r for obj in card["objectives"] for r in program["objectives"][obj]["references"]))
    references=[{"title":program["references"][r]["title"],"url":program["sources"][program["references"][r]["source"]]["url"]} for r in refs]
    data={"activity":{k:card[k] for k in ("id","goal","success","objectives")},"references":references,"config":config}
    # Même charte pour les anciens noms de variables et les littéraux fréquemment employés.
    colors={"#155e4c":"primary","#fbfaf6":"bg","#20241f":"ink","#d96a08":"accent","#e3f0ea":"soft","#fdebd8":"accent-soft","#d8d5cb":"line","#6e726b":"muted"}
    def theme_literals(block):
        return re.sub(r"#[\da-fA-F]{6}\b",lambda m:"var(--fj-"+colors[m[0].lower()]+")" if m[0].lower() in colors else m[0],block[0])
    html=re.sub(r"<style\b[^>]*>[\s\S]*?</style>",theme_literals,html,flags=re.I)
    html=insert_before_last(html,"</head>","<style data-fj-theme>\n"+styles+"\n</style>",card["file"])
    script="<script>\n(()=>{\nwindow.FJ_ACTIVITY="+js_data(data)+";\n"+common+"\n"+activity_js+"\n})();\n</script>"
    return insert_before_last(html,"</body>",script,card["file"])


def catalog_html(theme,all_data,template,styles,common,script):
    cards,themes,program,config=all_data
    title=themes[theme]["title"]["fr"] if theme else "Catalogue des activités"
    head='<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">\n'
    head+='<title>'+escape(title)+' · Gymnase — Frédéric Jaccard</title>\n<link rel="icon" href="'+FAVICON+'">\n'
    head+='<meta name="description" content="Activités interactives d’informatique et de mathématiques pour le gymnase. Recherche par cours, thème et objectif.">\n'
    head+='<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Quattrocento+Sans:wght@400;700&amp;display=swap">\n<style>'+styles+'</style>'
    def french_title(card):
        title = card["title"]["fr"].casefold().replace("œ", "oe").replace("æ", "ae")
        return ''.join(ch for ch in unicodedata.normalize("NFD", title) if not unicodedata.combining(ch))
    listed = [a for a in cards if not theme or a["theme"] == theme]
    if not themes.get(theme,{}).get("overview"):
        listed.sort(key=french_title)
    links=''.join('<li><a href="'+escape(a["file"])+'"><span aria-hidden="true">'+escape(a["emoji"])+'</span> '+escape(a["title"]["fr"])+'</a></li>' for a in listed)
    noscript='<noscript><h2>Activités</h2><ul>'+links+'</ul></noscript>'
    data={"activities":cards,"themes":themes,"program":program,"config":config}
    script='<script>\n(()=>{\nconst catalogue='+js_data(data)+';\n'+common+'\n'+script+'\n})();\n</script>'
    values={"HEAD":head,"SCRIPT":script,"NOSCRIPT":noscript,"INITIAL_THEME":theme}
    return re.sub(r"\{\{(HEAD|SCRIPT|NOSCRIPT|INITIAL_THEME)\}\}",lambda m:values[m[1]],template)


def build(out, preview_api=False):
    cards,themes,program,site=load_data()
    config={**site,"preview_api":preview_api}
    styles,common,act_js=(interface(name) for name in ("charte.css","commun.js","activite.js"))
    template,cat_css,cat_js=(interface(name) for name in ("catalogue.html","catalogue.css","catalogue.js"))
    for marker in ("{{HEAD}}","{{SCRIPT}}","{{NOSCRIPT}}","{{INITIAL_THEME}}"):
        check(template.count(marker)==1,f"{marker} absent ou en double dans le gabarit")
    target=out.resolve()
    check(target!=ROOT and target not in ROOT.parents,"Le dossier de sortie recouvre les sources")
    if ROOT in target.parents:
        check(target in (ROOT/"dist", ROOT/".apercu"),"Utilisez dist, .apercu ou un dossier extérieur pour le résultat")
    target.parent.mkdir(parents=True,exist_ok=True)
    # Construction complète avant de remplacer le contenu d’une sortie déjà identifiée.
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        built=Path(tmp)/"site";built.mkdir()
        for card in cards:
            if "/" in card["file"]:
                continue  # Copie intégrale de public/ ci-dessous, sans seconde interface.
            (built/card["file"]).write_text(activity_html(card,program,config,styles,common,act_js),encoding="utf-8")
        for theme in ["",*themes]:
            (built/((theme or "index")+".html")).write_text(catalog_html(theme,(cards,themes,program,config),template,styles+"\n"+cat_css,common,cat_js),encoding="utf-8")
        shutil.copyfile(ROOT/"CNAME",built/"CNAME")
        error_page = (ROOT/"404.html").read_text(encoding="utf-8")
        error_page = error_page.replace('href="index.html"', 'href="/index.html"')
        (built/"404.html").write_text(insert_before_last(error_page,"</head>","<style data-fj-theme>"+styles+"</style>","404.html"),encoding="utf-8")
        if (ROOT/"public").is_dir():
            for item in (ROOT/"public").iterdir():
                check(not (built/item.name).exists(),f"public/{item.name} masque une page générée")
                if item.is_dir(): shutil.copytree(item,built/item.name)
                else: shutil.copyfile(item,built/item.name)
        (built/".nojekyll").touch()
        (built/".fj-build").write_text("gymnase-v2\n",encoding="utf-8")
        if target.exists():
            check(target.is_dir() and ((target/".fj-build").is_file() or not any(target.iterdir())),f"Le dossier {target} contient des fichiers qui ne proviennent pas du générateur")
            previous=Path(tmp)/"precedent";target.rename(previous)
            try: built.rename(target)
            except OSError:
                previous.rename(target)
                raise
        else: built.rename(target)
    return cards


class EmbeddedCard(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.active=False;self.parts=[];self.seen=0

    def handle_starttag(self,tag,attrs):
        if tag=="script":
            a=dict(attrs)
            self.active=a.get("id")=="fiche-portail" and a.get("type")=="application/json"
            if self.active:self.seen+=1

    def handle_data(self,data):
        if self.active:self.parts.append(data)

    def handle_endtag(self,tag):
        if tag=="script":self.active=False


def embedded_card(contents):
    parser=EmbeddedCard();parser.feed(contents)
    check(parser.seen<=1,"Plusieurs fiches embarquées")
    if not parser.seen:
        return None
    data=json.loads("".join(parser.parts))
    check(isinstance(data,dict),"Fiche embarquée illisible")
    return data


def import_activity(src, sidecar):
    check(src.is_file() and src.suffix==".html","Un fichier .html est nécessaire")
    contents=src.read_text(encoding="utf-8-sig")
    themes,program=read_json(CAT/"themes.json"),read_json(CAT/"programme.json")
    registered={}
    for p in ACTIVITES.glob("*/fiche.json"):
        item=read_json(p);registered[item["file"]]=item
    for p in list(ACTIVITES.glob("*.html"))+list(ACTIVITES.glob("*/activite.html")):
        if p.resolve()==src.resolve() or (p.parent/"fiche.json").is_file():
            continue
        item=embedded_card(p.read_text(encoding="utf-8-sig"))
        if item is not None: registered[item["file"]]=item
    previous=registered.get(src.name)
    if sidecar: card=read_json(sidecar)
    else:
        embedded=embedded_card(contents)
        if embedded is not None: card=embedded
        elif previous: card=previous
        else: raise ValueError("Ajoutez la fiche JSON embarquée au HTML ou indiquez --fiche. Exemple et consigne pour votre agent dans le README.")
    if previous and "emoji" in previous:
        card.setdefault("emoji", previous["emoji"])
    validate_card(card,themes,program)
    check(card["file"]==src.name,"Le champ file doit correspondre au nom du HTML")
    check(not any(c["id"]==card["id"] and c["file"]!=src.name for c in registered.values()),"Cet identifiant possède déjà une autre adresse")
    check(not previous or previous["id"]==card["id"],"Cette adresse appartient déjà à une autre activité")
    check(not re.search(r'data-fj-theme\b',contents,re.I),"Cet HTML est déjà un export. Utilisez le HTML source.")
    check(re.search(r"</head>",contents,re.I) and re.search(r"</body>",contents,re.I),"Le HTML doit inclure une tête et un corps complets")
    folder=ACTIVITES/card["id"]
    loose=ACTIVITES/card["file"]
    check(not loose.exists() or loose.resolve()==src.resolve(), "Une version de ce HTML se trouve déjà dans activites. Pour la classer, passez ce fichier à ajouter.")
    folder.mkdir(exist_ok=True)
    target,out=folder/"activite.html",folder/"fiche.json"
    # Préparer les deux fichiers avant remplacement et restaurer la source en cas d’échec.
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        staging=Path(tmp)
        new_html,new_card=staging/"activite.html",staging/"fiche.json"
        new_html.write_text(contents,encoding="utf-8")
        new_card.write_text(json.dumps(card,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        old=staging/"origine.html"
        if target.exists(): shutil.copyfile(target,old)
        new_html.replace(target)
        try: new_card.replace(out)
        except OSError:
            if old.exists(): old.replace(target)
            else: target.unlink(missing_ok=True)
            raise
    if loose.exists() and loose.resolve()==src.resolve(): loose.unlink()
    print("Activité intégrée :",src.name)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    commands=cli.add_subparsers(dest="command",required=True)
    dst=commands.add_parser("construire");dst.add_argument("--sortie",type=Path,default=ROOT/"dist")
    commands.add_parser("verifier")
    imp=commands.add_parser("ajouter");imp.add_argument("html",type=Path);imp.add_argument("--fiche",type=Path)
    exp=commands.add_parser("exporter");exp.add_argument("id");exp.add_argument("--sortie",type=Path,required=True)
    app=commands.add_parser("apercu");app.add_argument("--port",type=int,default=8000);app.add_argument("--sans-navigateur",action="store_true")
    api=commands.add_parser("statistiques");api.add_argument("--base",required=True,type=Path);api.add_argument("--origine",required=True,action="append");api.add_argument("--port",type=int,default=8001);api.add_argument("--ecoute",default="127.0.0.1")
    a=cli.parse_args()
    if a.command=="ajouter":return import_activity(a.html,a.fiche)
    if a.command=="verifier":
        cards,*_=load_data();print(f"{len(cards)} fiches bilingues valides et toutes les adresses historiques couvertes.");return
    if a.command=="construire":
        cards=build(a.sortie);print(f"{len(cards)} activités dans {a.sortie.resolve()}");return
    if a.command=="exporter":
        cards,themes,program,site=load_data()
        card=next((c for c in cards if c["id"]==a.id),None)
        check(card,"Activité inconnue")
        check(not a.sortie.exists(),"Le fichier de destination existe déjà")
        domain=(ROOT/"CNAME").read_text(encoding="utf-8").strip()
        if "/" in card["file"]:
            folder=card["file"].split("/")[0]
            html=source_path(card).read_text(encoding="utf-8")
            html=html.replace('href="index.html"',f'href="https://{domain}/{folder}/"')
            html=html.replace('href="../"',f'href="https://{domain}/"')
            a.sortie.write_text(html,encoding="utf-8")
            return
        html=activity_html(card,program,{**site,"stats_url":"","preview_api":False,"catalogue_url":f"https://{domain}/index.html"},interface("charte.css"),interface("commun.js"),interface("activite.js"))
        routes={a["file"] for a in cards}|{k+".html" for k in themes}|{"index.html"}
        def public_link(match):
            prefix,quote,path=match.groups()
            return prefix+quote+(f"https://{domain}/" if path in routes else "")+path+quote
        html=re.sub(r"""(<a\b[^<>]*?\shref\s*=\s*)(["'])([\w-]+\.html)\2""",public_link,html,flags=re.I)
        a.sortie.write_text(html,encoding="utf-8");return
    if a.command=="apercu":
        out=ROOT/".apercu";cards=build(out,preview_api=True)
        httpd=serveur(out,Compteurs(ROOT/".local"/"usage.sqlite",[x["id"] for x in cards]),[],"127.0.0.1",a.port)
        url=f"http://127.0.0.1:{httpd.server_port}/";print("Aperçu :",url,flush=True)
        if not a.sans_navigateur:webbrowser.open(url)
    else:
        cards,*_=load_data()
        httpd=serveur(ROOT,Compteurs(a.base,[x["id"] for x in cards]),a.origine,a.ecoute,a.port,True)
        print("Service de statistiques sur le port",httpd.server_port,flush=True)
    try: httpd.serve_forever()
    except KeyboardInterrupt: pass
    finally: httpd.server_close()


if __name__=="__main__":
    try: main()
    except (ValueError,OSError) as err:
        print("Erreur :",err,file=sys.stderr);sys.exit(1)

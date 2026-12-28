# Parts that shops sell

Write for anyone with an Argentine Taunus from 1974 to 1984, with the 2.0 or 2.3 engine. Name the version or optional equipment when it matters. Put observations about the owner's own car in `mine/notes.json` beside these folders.

One JSON file per source: `campomar.json` for Campomar, `more.json` for all others. The website shows every record that has a place in `for` or `catalogue`, beside the part it replaces.

```json
{
  "source": "Shops and makers in Argentina, read on 2026-12-24",
  "parts": [{
    "code": "HF9058",
    "maker": "Hipper Freios",
    "name": "Disco Sólido, Delantero",
    "name_en": "Front brake disc, solid",
    "for": ["brake-discs"],
    "catalogue": [{"page": 158, "fig": "1"}],
    "fits": "certain",
    "why": "The page names this exact version but gives no size. The sizes here come from Brembo's page for the European Taunus 2.3 and from the workshop manual, which agree.",
    "sizes": {"diameter": "248 mm (Brembo); 247.7 mm (workshop manual)"},
    "ford": [],
    "listed_for": "FORD TAUNUS 2.3 8v SP5, 77/86",
    "shop": "Corven Autopartes (maker's catalogue: choose Ford, Taunus)",
    "url": "https://corvenautopartes.com.ar/catalogo/catalogo.php",
    "photos": [],
    "seen": "2026-12-24"
  }]
}
```

- `code`, `maker`, `name`, `listed_for`: as the page prints them. `name_en`: what it is, in plain English.
- `for`: parts of the diagnosis guide, by their `id`. `catalogue`: where it is in Ford's parts catalogue, as the page of the drawing and the number on it.
- `fits`: `certain` when the page names this engine, year or Ford number and nothing speaks against it. `likely` when it names the Taunus and the rest agrees. `ask` when something has to be compared or asked first.
- `why`: what speaks for it, and what to compare before buying. One to four short sentences for the owner.
- `sizes`: each with its source, unless it is from the same page.
- `photos`: file names in `photos/`, the best one first. `seen`: the day the page was read.

A record with only `code`, `name` and `photos` is in the shop's list for the Taunus but has no confirmed link to a part or diagram. It stays off the website.

`python tools/shop.py` finds unknown parts and pages and puts the rest on the website.

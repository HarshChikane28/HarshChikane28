"""Writes README.md. Visitors who ask for reduced motion get the still pictures."""
from pathlib import Path

ROOT = Path(__file__).parent.parent
ME = "https://github.com/HarshChikane28"


def pic(name, alt, size, href=None):
    p = (f'<picture><source media="(prefers-reduced-motion: reduce)" srcset="assets/{name}.png">'
         f'<img src="assets/live/{name}.png" {size} alt="{alt}"></picture>')
    return f'<a href="{href}">{p}</a>' if href else p


def head(name, alt):
    return pic(f"head-{name}", alt, 'height="42"')


def chips(items):
    return " ".join(pic(f"chips/{n.lower()}", n, 'height="34"', u) for n, u in items)


def lang(x):
    return f"{ME}?tab=repositories&amp;language={x}"


TIJI, ENTRY, LOAN, MOON, SHIP = (f"{ME}/{r}" for r in ("Tiji_AI", "Entryloc", "LoanApproval_ML", "Lunar_TerrainClassification", "OnePiece_Portfolio"))
VOICE, TIJI_LIVE = "https://clinic-voice-demo.vercel.app/", "https://tijiai.vercel.app"

islands = [("Design: open the ship's build log", SHIP), ("Tiji AI: open the live site", TIJI_LIVE), ("Voice agent: talk to the AI clinic receptionist", VOICE),
           ("Entryloc: open the repository", ENTRY), ("The final act: still unexplored. See what I am working on", f"{ME}?tab=repositories")]
chart = "".join(pic(f"voyage-{i}", a, 'width="20%"', u) for i, (a, u) in enumerate(islands, 1))

ALT = ("Line drawing of my ship, traced from its Blender model, with labels. Crow's nest: robotics and AI. Lanterns: Tiji AI. "
       "Cabin: Entryloc. Lower deck: voice agent. Bow: the final act. Text: Harsh, Software Engineer.")
STILL, DARK = "(prefers-reduced-motion: reduce)", "(prefers-color-scheme: dark)"
hero = (f'<a href="{SHIP}"><picture><source media="{STILL} and {DARK}" srcset="assets/hero-dark.png">'
        f'<source media="{STILL}" srcset="assets/hero-light.png"><source media="{DARK}" srcset="assets/live/hero-dark.png">'
        f'<img src="assets/live/hero-light.png" width="100%" alt="{ALT}"></picture></a>')

md = f"""{hero}

I'm an engineer with an artist's streak and a competitive one. I build AI products end to end, and I'm modelling a ship in Blender that will become my portfolio, with each part of it holding something I've made. This is its plan. Press it to read the build log.

<br/>

{head("skills", "Skills")}

Press any skill to see where I've used it.

**Languages**

{chips([("Python", lang("python")), ("TypeScript", lang("typescript")), ("JavaScript", lang("javascript")), ("SQL", TIJI)])}

**AI and machine learning**

{chips([("PyTorch", MOON), ("scikit-learn", LOAN), ("Ollama", ENTRY), ("Gemini", TIJI)])}

**Products, front to back**

{chips([("React", TIJI), ("Tailwind", TIJI), ("FastAPI", ENTRY), ("Flask", LOAN), ("Supabase", TIJI), ("PostgreSQL", TIJI), ("Redis", TIJI), ("Celery", TIJI), ("Docker", TIJI), ("Playwright", TIJI)])}

**3D**

{chips([("Blender", SHIP)])}

<br/>

{head("projects", "Projects")}

<table>
  <tr>
    <td width="50%" valign="top">
      {pic("project-entryloc", "Pixel art of an open ledger, gold coins and a lamp on a ship's desk", 'width="100%"', ENTRY)}
      <h3><a href="{ENTRY}">Entryloc</a></h3>
      <p>Turns bank statements into Tally entries for chartered accountants. Nothing is posted until the CA approves it.</p>
      <details>
        <summary><b>Open the ledger</b></summary>
        <ol>
          <li>Reads the bank's CSV or Excel export and checks every running balance.</li>
          <li>A local model suggests the ledger. If it isn't sure, it asks the CA.</li>
          <li>Plain code does the GST and money maths.</li>
          <li>Entries go to a shadow company first, then to the live books.</li>
          <li>Every correction the CA makes teaches it for next time.</li>
        </ol>
        <sub>Python, FastAPI, Ollama, SQLite, TallyPrime</sub>
      </details>
    </td>
    <td width="50%" valign="top">
      {pic("project-tiji", "Pixel art of a lighthouse sending out signals across a night sea", 'width="100%"', TIJI_LIVE)}
      <h3><a href="{TIJI_LIVE}">Tiji AI</a></h3>
      <p>Finds what's working on Instagram, X and LinkedIn, and writes new content from what it learns.</p>
      <details>
        <summary><b>Climb the lighthouse</b></summary>
        <ol>
          <li>Collects posts by profile or hashtag.</li>
          <li>Filters out anything it has already seen.</li>
          <li>Reads the sentiment behind each post.</li>
          <li>Writes new content with Gemini.</li>
          <li>Exports the results to Google Sheets.</li>
        </ol>
        <sub>React, TypeScript, FastAPI, Celery, Redis, Supabase, Gemini</sub><br/>
        <a href="{TIJI}">Read the code</a>
      </details>
    </td>
  </tr>
</table>

<br/>

{head("interests", "Interests")}

<table>
  <tr>
    <td width="50%" valign="top">
      {pic("interest-robotics", "Pixel art of a robot arm holding a glowing cube on a workbench", 'width="100%"')}
      <h3>Robotics</h3>
      <p>I like the moment code leaves the screen and has to deal with the real world: sensing it, moving through it, and recovering when it gets something wrong.</p>
    </td>
    <td width="50%" valign="top">
      {pic("interest-ai", "Pixel art of a small rover on a cratered moon, with a detection frame around one crater", 'width="100%"', MOON)}
      <h3>AI and ML</h3>
      <p>Models that run locally, learn from corrections and know when to ask a human. Also computer vision, like this <a href="{MOON}">lunar terrain classifier</a> I worked on with a teammate.</p>
    </td>
  </tr>
</table>

<br/>

{head("voyage", "The voyage so far")}

Press an island to land on it.

{chart}
"""
(ROOT / "README.md").write_text(md, encoding="utf-8", newline="\n")

"""
APP: the Streamlit page. Run it with:  streamlit run app.py

This file only arranges the page: the sidebar controls, the book header, the two tabs.
The work happens in analysis.py (catalog, text, counting) and pictures.py (cloud, colours, covers);
the values you may want to change are in settings.py. README.md explains the whole flow.

Streamlit reruns this whole file top to bottom every time the reader changes a control.
st.cache_data remembers results (the catalog, a downloaded book, a drawn cloud) so a rerun only
redoes the steps whose inputs changed.
"""
import re

import altair as alt
import pandas as pd
import streamlit as st
from PIL import Image

import analysis
import pictures
import settings as S
from word_lens import word_lens

# ---------------------------------------------------------------------------
# Cached versions of the slow steps
# ---------------------------------------------------------------------------
# Errors are not cached, so if a download fails, the next rerun tries again.

@st.cache_data(ttl=7 * 24 * 3600, show_spinner="Loading the Gutenberg catalog…")
def cached_catalog():
    return analysis.load_catalog()


@st.cache_data(show_spinner=False)
def cached_text(book_id):
    raw, source = analysis.get_text(book_id)
    return analysis.strip_boilerplate(raw), source


@st.cache_data(show_spinner=False)
def cached_counts(text, extra_words):
    return analysis.count_words(text, extra_words)


@st.cache_data(show_spinner=False)
def cached_cloud_with_boxes(freqs, shape, accent, max_words, colours, horizontal, background, font):
    # font is part of the cache key: changing settings.CLOUD_FONT redraws instead of serving old clouds
    return pictures.build_cloud(freqs, shape, accent, max_words, colours, horizontal, background)


@st.cache_data(show_spinner=False)
def cached_cover(book_id, title, author, font):
    # font is part of the cache key, so drawn title plates follow a font change too
    return pictures.cover_image(book_id, title, author)


# ---------------------------------------------------------------------------
# Page parts
# ---------------------------------------------------------------------------

def page_style_and_banner():
    """Paper background and the banner with the app title set over its empty top-left.
    Fonts and link colour live in .streamlit/config.toml; the two images are served from static/."""
    st.markdown("""
<style>
/* Paper and ink, with teal as the one cool accent (bookcloth teal beside the oxblood). */
:root { --teal: #1F6B66; --oxblood: #7A1F2B; --ink: #1F1B16;
        --card: rgba(255, 250, 242, .72); --line: rgba(31, 27, 22, .10); --ease: cubic-bezier(.2, .8, .2, 1); --rise: cubic-bezier(.22, 1, .36, 1); }
[data-testid="stAppViewContainer"] { background-image: url('app/static/paper.webp'); background-size: 1024px; }
[data-testid="stHeader"] { background: rgba(246, 233, 214, .92); }
[data-testid="stMainBlockContainer"] { max-width: 1240px; padding: 3.5rem clamp(1rem, 4vw, 3rem) 3rem; }
[data-testid="stMetricValue"], [data-testid="stDataFrame"] { font-variant-numeric: tabular-nums; }
/* Type finish: smoothing, and tighter tracking as headings get bigger (both skills' rules) */
html, body { -webkit-font-smoothing: antialiased; -moz-osx-font-smoothing: grayscale; }
h1, h2 { letter-spacing: -.02em; } h3 { letter-spacing: -.01em; }
[data-testid="stMetricValue"] { color: var(--teal); }

/* Sidebar: a teal spine on the left edge and teal section labels */
[data-testid="stSidebar"] { border-right: 1px solid var(--line); box-shadow: inset 4px 0 0 var(--teal); }
[data-testid="stSidebar"] h3 { color: var(--teal); font-size: 1.05rem; letter-spacing: .01em; }

/* Hero: enters once on load */
.hero { position: relative; height: clamp(150px, 17vw, 230px); margin: -1.5rem 0 1rem; }
/* the banner's cream is peachier than the paper; this pulls it to the paper's tone so no tinted box shows */
.hero .art { position: absolute; inset: 0 0 0 50%; background: url('app/static/banner.webp') right bottom / contain no-repeat; filter: saturate(.6) brightness(1.04); }
.hero .title { position: absolute; left: 0; top: 16%; max-width: 48%; z-index: 1; }
.hero h1 { margin: 0; padding: 0; font-size: clamp(1.8rem, 3.2vw, 2.8rem); line-height: 1.08; letter-spacing: -.025em; }
.author { margin: -.4rem 0 .6rem; font-size: 1.05rem; color: #5A4E42; }
.hero .title p { margin: .8rem 0 0; padding-top: .6rem; border-top: 2px solid var(--teal); max-width: 22rem; color: #5A4E42; font-size: .95rem; }
/* Motion layer (from MotionSites "Shelf Hero": paper, tactile, a book turned towards you). CSS only, plays once on load. */
@keyframes blurRise { from { opacity: 0; transform: translateY(22px); filter: blur(10px); } to { opacity: 1; transform: none; filter: blur(0); } }
@keyframes fadeRise { from { opacity: 0; transform: translateY(18px); } to { opacity: 1; transform: none; } }
@keyframes settle { from { opacity: 0; transform: scale(1.06); } to { opacity: 1; transform: none; } }
@keyframes drift { to { transform: translateY(-8px); } }
.hero h1 .line { display: block; animation: blurRise .9s var(--rise) both; }
.hero h1 .line + .line { animation-delay: .12s; }
.hero [data-testid="stHeaderActionElements"] { display: none; }   /* Streamlit's anchor icon would add a third line */
.hero .title p { animation: fadeRise .9s var(--rise) .3s both; }
.hero .art { animation: settle 1.4s var(--rise) both, drift 7s ease-in-out 1.4s infinite alternate; }   /* pages slowly lift */
[class*="st-key-book-"] { animation: fadeRise .8s var(--rise) .4s both; }
[class*="st-key-results-"] { animation: fadeRise .8s var(--rise) .55s both; }
/* Lamp light: a warm glow over the banner's lamp that slowly breathes */
.hero .art::after { content: ""; position: absolute; inset: 0; pointer-events: none;
  background: radial-gradient(circle at 86% 30%, rgba(255, 196, 92, .55), rgba(255, 196, 92, 0) 20%);
  animation: glow 4.5s ease-in-out infinite alternate; }
@keyframes glow { from { opacity: .35; } to { opacity: 1; } }
/* Stats strip: three real numbers rise in one after another */
.stats { display: flex; flex-wrap: wrap; gap: .75rem; margin: .2rem 0 1rem; }
.stat { flex: 1 1 9rem; min-width: 0; padding: .7rem .9rem; border-radius: 12px; background: rgba(31, 107, 102, .07);
  border: 1px solid rgba(31, 107, 102, .14); animation: fadeRise .7s var(--rise) both; }
.stat:nth-child(2) { animation-delay: .1s; } .stat:nth-child(3) { animation-delay: .2s; }
.stat b { display: block; font-family: Literata, Georgia, serif; font-weight: 500; font-size: clamp(1.25rem, 2.2vw, 1.7rem); letter-spacing: -.02em;
  line-height: 1.15; color: var(--teal); font-variant-numeric: tabular-nums; overflow-wrap: anywhere; }
.stat span { font-size: .8rem; color: #5A4E42; }
/* Tabs: the panel fades up when you switch */
[data-testid="stTabPanel"] { animation: fadeRise .45s var(--rise) both; }
/* Cards lift 2px on hover */
[class*="st-key-book-"], [class*="st-key-results-"] { transition: transform .25s var(--rise), box-shadow .25s var(--rise); }
[class*="st-key-book-"]:hover, [class*="st-key-results-"]:hover { transform: translateY(-2px);
  box-shadow: 0 1px 2px rgba(31,27,22,.05), 0 20px 40px -20px rgba(31,27,22,.32); }
/* The Saved tag catches the light every few seconds */
.saved-chip { background-image: linear-gradient(110deg, transparent 35%, rgba(255,255,255,.75) 50%, transparent 65%);
  background-size: 250% 100%; background-repeat: no-repeat; animation: shine 3.5s ease-in-out 1.2s infinite; }
@keyframes shine { 0% { background-position: 130% 0; } 40%, 100% { background-position: -30% 0; } }
/* Streamlit dims the page to 33% while it recomputes; a gentler dim keeps it feeling live */
[data-stale="true"] { opacity: .72 !important; transition: opacity .3s; }

/* Book header and results sit on soft paper cards, so the page has depth instead of one flat sheet */
[class*="st-key-book-"], [class*="st-key-results-"] { background: var(--card); border: 1px solid var(--line); border-radius: 16px;
  padding: clamp(1rem, 2.2vw, 1.75rem); box-shadow: 0 1px 2px rgba(31,27,22,.04), 0 12px 32px -18px rgba(31,27,22,.25); }
/* Signature: the cover stands half-turned like a book pulled from the shelf, its spine edge showing; hover turns it to face you */
[class*="st-key-book-"] [data-testid="stImage"] { perspective: 900px; }
[class*="st-key-book-"] img { border-radius: 2px 6px 6px 2px; border-left: 5px solid #3B2B22; transform-origin: left center;
  transform: rotateY(16deg) rotateZ(-1.5deg); box-shadow: 14px 16px 28px -14px rgba(31,27,22,.55);
  transition: transform .7s var(--rise), box-shadow .7s var(--rise); }
[class*="st-key-book-"] img:hover { transform: rotateY(0) translateY(-4px) scale(1.03); box-shadow: 0 24px 36px -16px rgba(31,27,22,.5); }
[class*="st-key-book-"] [data-testid="stHorizontalBlock"] { flex-wrap: nowrap; align-items: center; }
[class*="st-key-book-"] [data-testid="stColumn"] { min-width: 0; flex: 1 1 0; }
[class*="st-key-book-"] [data-testid="stColumn"]:first-child { flex: 0 0 auto; width: auto; }
[class*="st-key-book-"] h2 { overflow-wrap: anywhere; }

/* Actions stay oxblood (one action colour); teal marks structure: spine, labels, rule, links, figures.
   Buttons step on hover and press on click (150ms in, 120ms out, 90ms press). */
[data-testid="stTab"] { min-height: 44px; }
[data-testid="stTab"][aria-selected="true"] p { font-weight: 600; }
.stDownloadButton button, .stButton button { min-height: 44px; transition: transform .12s var(--ease), background-color .15s, border-color .15s; }
.stDownloadButton button:hover, .stButton button:hover { transform: translateY(-1px); border-color: var(--oxblood); color: var(--oxblood); background: rgba(122, 31, 43, .06); }
.stDownloadButton button:active, .stButton button:active { transform: translateY(1px) scale(.985); transition-duration: .09s; }
/* Aqua (Pantone Aqua Splash) means "saved": the ✓ chip and the switch track. Surfaces only, ink text on it. */
.saved-chip { background-color: #85CED1; color: var(--ink); border-radius: 999px; padding: .1rem .55rem; font-size: .8rem; font-weight: 600; white-space: nowrap; }
.saved-note { font-size: .85rem; color: #5A4E42; line-height: 1.5; }
.st-key-saved_only label:has(input:checked) > span + div { background-color: #85CED1 !important; }
/* Streamlit's "Press Enter to apply" sits on top of the text in narrow sidebar boxes; the hint lives in the ? tooltip */
[data-testid="InputInstructions"] { display: none; }
:focus-visible { outline: 2px solid var(--oxblood) !important; outline-offset: 2px; }
a { text-decoration-color: rgba(31,107,102,.35); text-underline-offset: 3px; }
a:hover { text-decoration-color: currentColor; }

/* Phones: title, then art, then the book row with a small cover beside the title */
@media (max-width: 640px) {
  [data-testid="stMainBlockContainer"] { padding-top: 4.5rem; }
  .hero { height: auto; margin-top: 0; }
  .hero .title { position: static; max-width: none; margin-bottom: .75rem; }
  .hero .art { position: static; height: 40vw; background-position: center bottom; background-size: cover; }
  [class*="st-key-book-"] [data-testid="stHorizontalBlock"] { gap: 1rem; align-items: flex-start; }
  [class*="st-key-book-"] [data-testid="stColumn"]:first-child { flex: 0 0 84px; }
  [class*="st-key-book-"] img { width: 84px !important; }
  [class*="st-key-book-"] [data-testid="stCaptionContainer"] { display: none; }
  [class*="st-key-book-"] h2 { font-size: 1.5rem; }
  .stats { gap: .35rem; }
  .stat { flex-basis: 100%; padding: .35rem .6rem; display: flex; align-items: baseline; gap: .45rem; }
  .stat b { font-size: 1.05rem; display: inline; }
}
/* Touch screens: drop the endless animations (drift, lamp glow, shine) so scrolling stays smooth */
@media (hover: none) {
  .hero .art { animation: settle 1.4s var(--rise) both; }
  .hero .art::after, .saved-chip { animation: none; }
}
@media (prefers-reduced-motion: reduce) { *, *::before, *::after { animation: none !important; transition: none !important; } }
</style>
<div class="hero">
  <div class="title"><h1><span class="line">Project Gutenberg</span><span class="line">Word Clouds</span></h1>
  <p>Pick a classic and see which words it leans on most.</p></div>
  <div class="art" role="img" aria-label="Engraving of open books on a library desk, their pages turning into birds"></div>
</div>
""", unsafe_allow_html=True)


def saved_ids():
    """IDs of books whose full text is saved in data/texts/ (file names like 1342.txt or pg1342.txt).
    Not cached, so books downloaded during this run show up too."""
    found = (re.search(r"\d+", p.stem) for p in S.TEXTS_DIR.glob("*.txt")) if S.TEXTS_DIR.exists() else ()
    return {int(m.group()) for m in found if m}


def choose_book(catalog):
    """Sidebar: browse every book A-Z with its ID, or search by title, author or ID.
    Saved books (full text in the app) carry a ✓ and always work.
    Returns the chosen book's catalog row (with .name = its ID), or None."""
    saved = saved_ids()
    st.sidebar.subheader("Choose a book")
    st.sidebar.markdown(f'<p class="saved-note"><span class="saved-chip">✓</span> = one of the {len(saved)} books '
                        "saved in the app; these always work. Others download from Project Gutenberg, which can fail.</p>",
                        unsafe_allow_html=True)
    saved_only = st.sidebar.toggle("Saved books only", key="saved_only")
    query = st.sidebar.text_input("Search title, author or Gutenberg ID",
                                  placeholder="e.g. Middlemarch, Dickens, or 1342").strip()
    if saved_only:
        books = catalog[catalog.index.isin(saved)]
        if query:
            books = books[books.index.isin(analysis.search(catalog, query).index)]
        label = f"{len(books):,} saved books, A–Z"
    elif query:
        books = analysis.search(catalog, query)
        label = f"{len(books):,} matching books, A–Z"
    else:
        letter = st.sidebar.selectbox(
            "Browse titles starting with", analysis.LETTERS, index=analysis.LETTERS.index(S.DEFAULT_LETTER),
            format_func=lambda c: "Other (0–9, symbols)" if c == "#" else c)
        books = analysis.books_under(catalog, letter)
        label = f"{len(books):,} books under {letter}, A–Z"
    if books.empty:
        st.sidebar.info(f'No books match "{query}".' if query else "No saved books found.")
        return None

    ids = list(books.index)
    book_id = st.sidebar.selectbox(
        label, ids, index=ids.index(S.DEFAULT_BOOK_ID) if S.DEFAULT_BOOK_ID in ids else 0,
        format_func=lambda i: ("✓ " if i in saved else "") +
                              f"{books.at[i, 'Title'][:80]} — {books.at[i, 'Author']} · #{i}")
    return catalog.loc[book_id]


def cloud_settings():
    """Sidebar controls for the cloud. Returns (max_words, excluded words, colour scheme, horizontal share)."""
    st.sidebar.divider()
    st.sidebar.subheader("Word cloud settings")
    low, high, start = S.MAX_WORDS
    max_words = st.sidebar.slider("Maximum words", low, high, start, step=25)
    st.session_state.setdefault("excluded", S.DEFAULT_EXCLUDED)
    excluded = st.sidebar.text_input("Words to exclude (comma-separated)", key="excluded",
                                     help="Separate words with commas. Press Enter or click outside the box to apply.")
    colour_style = st.sidebar.selectbox(
        "Colour scheme", S.COLOUR_STYLES,
        help="Stronger colours mark more frequent words. The bar chart uses the same colours.")
    angle = st.sidebar.selectbox(
        "Word angles", list(S.ANGLES),
        help="How many words run vertically. The word cloud library draws only horizontal and vertical words.")
    excluded_words = tuple(w.strip() for w in excluded.split(",") if w.strip())
    return max_words, excluded_words, colour_style, S.ANGLES[angle]


def choose_shape(book):
    """Sidebar: the cloud shape, preselected from the book's subjects (analysis step 6)."""
    auto, _ = analysis.pick_shape(book["Subjects"], book["Bookshelves"])
    shapes = {shape: colour for _, shape, colour in S.GENRE_RULES} | {S.DEFAULT_SHAPE[0]: S.DEFAULT_SHAPE[1]}
    shape = st.sidebar.selectbox(
        "Cloud shape", list(shapes), index=list(shapes).index(auto),
        format_func=lambda s: s.replace("_", " ").capitalize() + (" (chosen from subjects)" if s == auto else ""))
    return shape, shapes[shape]


def book_header(book, total, source, counts):
    # key per book: a new book mounts a new container, so the entrance animation plays again
    left, right = st.container(key=f"book-{book.name}").columns([1, 5], gap="large")
    with left:
        cover, is_gutenberg_cover = cached_cover(book.name, book["Title"], book["Author"], S.CLOUD_FONT.name)
        st.image(cover, width=140,    # fixed: "stretch" blew the small cover up to full width on phones
                 caption="Cover from Project Gutenberg" if is_gutenberg_cover else f"Title plate for {book['Title']}")
    with right:
        st.header(book["Title"])
        if book["Author"]:
            st.markdown(f'<p class="author">by {book["Author"]}</p>', unsafe_allow_html=True)
        top_word, top_count = counts.most_common(1)[0]
        st.markdown(f'<div class="stats"><div class="stat"><b>{total:,}</b><span>words in the book</span></div>'
                    f'<div class="stat"><b>{len(counts):,}</b><span>different words counted</span></div>'
                    f'<div class="stat"><b>{top_word}</b><span>most used, {top_count:,} times</span></div></div>',
                    unsafe_allow_html=True)
        saved_tag = '<span class="saved-chip">✓ Saved in the app</span> &nbsp;' if source.startswith("data/") else ""
        st.markdown(f"{saved_tag}Gutenberg ID {book.name} &nbsp;·&nbsp; "
                    f"text from {source} &nbsp;·&nbsp; "
                    f"[Open on gutenberg.org](https://www.gutenberg.org/ebooks/{book.name})", unsafe_allow_html=True)
        if book["Subjects"]:
            st.caption("Subjects: " + book["Subjects"].replace(";", " ·"))


def frequency_tab(counts, total, colours, book_id):
    low, high, start = S.CHART_WORDS
    n = st.slider("Words to show", low, high, start)

    df = pd.DataFrame(counts.most_common(n), columns=["Word", "Count"])
    df["per10k"] = (df["Count"] / total * 10_000).round(1)    # how often per 10,000 words of the book
    df["colour"] = df["Word"].map(colours)                     # same colour as in the cloud

    base = alt.Chart(df).encode(
        x=alt.X("Count:Q", title="Occurrences"),
        y=alt.Y("Word:N", sort="-x", title=None),
        tooltip=[alt.Tooltip("Word:N"), alt.Tooltip("Count:Q", format=","),
                 alt.Tooltip("per10k:Q", title="Per 10,000 words")],
    )
    bars = base.mark_bar(cornerRadiusEnd=3).encode(color=alt.Color("colour:N", scale=None, legend=None))
    labels = base.mark_text(align="left", dx=4, font="Inter", fontSize=12, color=S.INK).encode(
        text=alt.Text("Count:Q", format=","))
    chart = ((bars + labels).properties(height=24 * len(df) + 30)
             .configure(background="transparent")
             .configure_axis(labelFont="Inter", titleFont="Inter", labelColor=S.INK, titleColor=S.INK,
                             labelFontSize=13, grid=False)
             .configure_view(stroke=None))
    st.altair_chart(chart, width="stretch")

    table = df.drop(columns="colour").rename(columns={"per10k": "Per 10,000 words"})
    table.insert(0, "Rank", range(1, len(table) + 1))
    st.dataframe(table, hide_index=True, width="stretch")

    every_word = pd.DataFrame(counts.most_common(), columns=["Word", "Count"])
    every_word.insert(0, "Rank", range(1, len(every_word) + 1))
    every_word["Per 10,000 words"] = (every_word["Count"] / total * 10_000).round(2)
    st.download_button("Download CSV (all words)", every_word.to_csv(index=False),
                       file_name=f"word_counts_{book_id}.csv", mime="text/csv")


# ---------------------------------------------------------------------------
# The page, top to bottom
# ---------------------------------------------------------------------------

def exclude_from_lens(key):
    """Callback for the word lens's "Exclude this word": adds the word to the sidebar's exclude box.
    Runs before the rerun, which is when Streamlit allows changing a widget's value."""
    def add():
        word = (st.session_state.get(key) or {}).get("exclude")
        words = [w.strip() for w in st.session_state["excluded"].split(",") if w.strip()]
        if word and word not in words:
            st.session_state["excluded"] = ", ".join(words + [word])
    return add


def main():
    st.set_page_config(page_title="Gutenberg Word Clouds", page_icon=Image.open(S.ASSETS / "favicon.png"),
                       layout="wide")
    page_style_and_banner()
    st.sidebar.image(str(S.ASSETS / "logo.png"), width=96)

    # Step 1: the catalog
    catalog, source, problems = cached_catalog()
    for problem in problems:
        st.sidebar.warning(f"Catalog source skipped — {problem}")
    if catalog is None:
        st.sidebar.warning("No catalog could be loaded, so only a few classics are listed.")
        catalog = analysis.featured_catalog()
    else:
        st.sidebar.caption(f"{len(catalog):,} English books listed")

    # Step 2: the reader picks a book and the settings
    book = choose_book(catalog)
    max_words, excluded_words, colour_style, horizontal = cloud_settings()
    if book is None:
        st.info("Choose a book in the sidebar: browse A–Z, or search by title, author or Gutenberg ID.")
        st.stop()
    shape, accent = choose_shape(book)

    # Steps 3 and 4: get and clean the text
    try:
        with st.spinner("Fetching the book…"):
            text, source = cached_text(book.name)
    except analysis.NoTextFile:
        st.warning(f"Book {book.name} has no plain-text file on Project Gutenberg; some books are only "
                   "audio or page images. Try searching for another edition of the same title.")
        st.stop()
    except analysis.GutenbergUnreachable:
        st.info(f"**{book['Title']}** isn't saved in this app, and it couldn't be downloaded from "
                "Project Gutenberg just now. Try Retry, or pick one of the saved books.")
        st.button("Retry")    # clicking reruns the page, and the failed download was not cached
        st.stop()

    # Step 5: count
    counts, total = cached_counts(text, excluded_words)
    if total < S.MIN_BOOK_WORDS or not counts:
        st.warning(f"This text has only {total:,} words after removing the Gutenberg header, "
                   "which is too short to analyse. Try another book.")
        st.stop()

    # Show the results
    book_header(book, total, source, counts)
    top = counts.most_common(max_words)
    colours = pictures.word_colours(top, colour_style, accent)     # one colour scale for cloud and chart
    tab_cloud, tab_freq = st.container(key=f"results-{book.name}").tabs(["Word cloud", "Word frequency"])
    with tab_cloud:
        with st.spinner("Drawing the word cloud…"):
            background = S.CLOUD_BACKGROUNDS.get(colour_style, S.CREAM)
            outline = S.OXBLOOD if background != S.CREAM else accent     # brass and teal outlines vanish on aqua
            png, boxes = cached_cloud_with_boxes(tuple(top), shape, outline, max_words, colours, horizontal, background, S.CLOUD_FONT.name)
        word_lens(png, boxes, counts, total, key=f"lens-{book.name}", on_exclude=exclude_from_lens(f"lens-{book.name}"))
        st.download_button("Download PNG", png, file_name=f"cloud_{book.name}.png", mime="image/png")
    with tab_freq:
        frequency_tab(counts, total, colours, book.name)

    st.divider()
    st.caption("Texts from Project Gutenberg (gutenberg.org). Word counts use the plain-text edition, "
               "with the Gutenberg header and licence removed.")


if __name__ == "__main__":
    main()

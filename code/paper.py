"""Turns the report's text into a two-column journal-style LaTeX file. Called by 05_report.py, so both versions share every word and number."""
import re
body, refs, abstract, keys = [], [], [], ""
_cap, _sec, _front, _last = None, 0, True, None
WIDE_T, WIDE_F = {2, 6}, {"fig5_competing_outcomes", "fig3_size_stage"}
nt = nf = 0
def esc(t):
    urls = []
    def keep(m):
        u = m.group(0); tail = ""
        while u[-1] in ".,": tail = u[-1]+tail; u = u[:-1]
        urls.append(u); return f"\x00{len(urls)-1}\x01{tail}"
    t = re.sub(r"https?://\S+", keep, t)
    t = re.sub(r"([&%$#_])", r"\\\1", t)
    t = re.sub(r'"([^"]*)"', r"``\1''", t).replace("\u201c", "``").replace("\u201d", "''").replace("\u2019", "'")
    t = re.sub(r"\[(\d+(?:, \d+)*)\]", lambda m: r"\cite{"+",".join("r"+x for x in m.group(1).split(", "))+"}", t)
    t = re.sub(r" (\\cite)", r"~\1", t)
    t = re.sub(r"\b(Table|Section) (\d+)", lambda m: {"Table": r"Table~\ref{t%s}", "Section": r"Section~\ref{s%s}"}[m.group(1)] % m.group(2), t)
    t = t.replace("Figures 1 and 2", r"Figures~\ref{f1} and~\ref{f2}")
    t = re.sub(r"\bFigure (\d+)", r"Fig.~\\ref{f\1}", t)
    return re.sub("\x00(\\d+)\x01", lambda m: r"\url{"+urls[int(m.group(1))]+"}", t)
def _close():
    global _last
    if _last == "list": body.append(r"\end{itemize}")
    _last = None
def h1(t):
    global _sec, _front; _close(); m = re.match(r"(\d+)\. (.*)", t)
    if t == "Abstract": return
    _front = False
    if t == "References": return
    if m: _sec = int(m.group(1)); body.append(r"\section{%s}\label{s%d}" % (up(m.group(2)), _sec))
    else: body.append(r"\section*{%s}" % up(t))
up = lambda t: esc(t.upper().replace("7(A)", "7(a)"))
def h2(t): _close(); body.append(r"\subsection{%s}" % esc(t))
def para(t, style, lead):
    global _last, keys
    if _front:
        if lead == "Keywords:": keys = esc(t)
        else: abstract.append(esc(t))
        return
    x = (r"\textbf{%s} " % esc(lead) if lead else "")+esc(t)
    if style == "List Bullet":
        if _last != "list": body.append(r"\begin{itemize}"); _last = "list"
        body.append(r"\item "+x)
    else: _close(); body.append(x+"\n")
def caption(t): global _cap; _close(); _cap = t
def table(head, rows, widths, num):
    global nt; nt += 1; wide = nt in WIDE_T; s = "*" if wide else ""
    if nt == 1: spec = r"@{}>{\raggedright\arraybackslash}p{0.25\linewidth}>{\raggedright\arraybackslash}X>{\raggedright\arraybackslash}p{0.27\linewidth}@{}"
    elif nt == 6: spec = "@{}X"+"l"*(len(head)-1)+"@{}"
    elif len(head) == 2: spec = "@{}Xr@{}"
    else: spec = "@{}X"+"r"*(len(head)-1)+"@{}"
    line = lambda r: " & ".join(esc(str(c)) for c in r)+r" \\"
    body.append("\n".join([r"\begin{table%s}[%s]" % (s, "t" if wide else "tb"), r"\caption{%s}\label{t%d}" % (esc(_cap), nt), r"\small",
        r"\begin{tabularx}{\linewidth}{%s}" % spec, r"\hline\hline\rule{0pt}{2.5ex}%", line(head)+r"[0.3ex]", r"\hline\rule{0pt}{2.5ex}%", *(line(r)+("[0.3ex]" if r is rows[-1] or nt == 1 else "") for r in rows), r"\hline\hline", r"\end{tabularx}", "%NOTE", r"\end{table%s}" % s])+"\n")
def note(t):
    i = max(k for k, b in enumerate(body) if "%NOTE" in b)
    body[i] = body[i].replace("%NOTE", r"\par\smallskip\footnotesize "+esc(t))
def figure(name, t):
    global nf; nf += 1; _close(); s = "*" if name in WIDE_F else ""
    body.append("\n".join([r"\begin{figure%s}[t]" % s, r"\centering", r"\includegraphics[width=\linewidth]{%s.pdf}" % name, r"\caption{%s}\label{f%d}" % (esc(t), nf), r"\end{figure%s}" % s])+"\n")
def ref(i, t): refs.append(r"\bibitem{r%d} %s" % (i, esc(t)))
HEAD = r"""% Written by code/05_report.py. Change the text there, not here.
\documentclass[10pt,twocolumn,letterpaper]{article}
\usepackage[T1]{fontenc}
\usepackage[utf8]{inputenc}
\usepackage{palatino}
\usepackage[left=0.75in,right=0.75in,top=0.95in,bottom=0.95in,headsep=0.25in,columnsep=0.25in]{geometry}
\usepackage{microtype}
\usepackage{graphicx}
\usepackage{array}
\usepackage{tabularx}
\usepackage{xcolor}
\usepackage{caption}
\usepackage{titlesec}
\usepackage{enumitem}
\usepackage{fancyhdr}
\usepackage[hyphens]{url}
\usepackage[colorlinks=true,linkcolor=red,citecolor=blue,urlcolor=blue]{hyperref}
\urlstyle{same}
\def\UrlBreaks{\do\/\do\-\do\_\do\.\do\a\do\b\do\c\do\d\do\e\do\f\do\g\do\0\do\1\do\2\do\3\do\4\do\5\do\6\do\7\do\8\do\9}
\renewcommand{\thesection}{\Roman{section}}
\renewcommand{\thesubsection}{\Alph{subsection}}
\renewcommand{\thetable}{\Roman{table}}
\renewcommand{\figurename}{FIG.}
\renewcommand{\tablename}{TABLE}
\captionsetup{labelsep=colon,justification=centering,font=small}
\titleformat{\section}{\normalfont\small\bfseries\centering}{\thesection.}{0.9em}{}
\titleformat{\subsection}{\normalfont\small\bfseries\centering}{\thesubsection.}{0.7em}{}
\titlespacing{\section}{0pt}{2.2ex plus 1ex minus .3ex}{1.4ex plus .4ex}
\titlespacing{\subsection}{0pt}{1.8ex plus .8ex minus .2ex}{1ex plus .3ex}
\setlist[itemize]{leftmargin=1.2em,itemsep=1pt,topsep=3pt,parsep=1pt}
\setlength{\parindent}{1em}
\renewcommand{\topfraction}{0.9}
\renewcommand{\dbltopfraction}{0.9}
\renewcommand{\textfraction}{0.08}
\renewcommand{\floatpagefraction}{0.8}
\renewcommand{\dblfloatpagefraction}{0.8}
\pagestyle{fancy}\fancyhf{}\renewcommand{\headrulewidth}{0pt}\fancyhead[R]{\small\thepage}
\fancypagestyle{plain}{\fancyhf{}}
\renewcommand{\thefootnote}{\fnsymbol{footnote}}
\emergencystretch=1.5em
\hypersetup{pdftitle={A Reference Class for Publicly Supported Capital Projects},pdfauthor={Flavia Abane Ayolka}}
\begin{document}
"""
def write(path, A, version):
    _close(); path.parent.mkdir(exist_ok=True)
    top = r"""\twocolumn[\begin{center}
{\large\bfseries A Reference Class for Publicly Supported Capital Projects:\\ Loan Outcomes in the SBA 504 Program, FY1991 to FY2026\par}
\vspace{1.1em}%s\textsuperscript{\textcolor{red}{$\ast$}}\par\vspace{.25em}
{\small\itshape %s\par ORCID: \href{https://orcid.org/%s}{%s}\par}
{\small (Technical report with a proposed minimum data standard. Benchmark version %s, 31 December 2026)\par}
\vspace{.5em}
\begin{minipage}{0.79\textwidth}\small\setlength{\parindent}{1em}
\indent %s\par
\noindent\textbf{Keywords:} %s
\end{minipage}\end{center}\vspace{1.6em}]
\thispagestyle{plain}
\begingroup\renewcommand{\thefootnote}{\textcolor{red}{$\ast$}}\footnotetext{\href{mailto:%s}{%s}}\endgroup
""" % (A["name"], A["affiliation"], A["orcid"], A["orcid"], version, " ".join(abstract[2:] if abstract[0].startswith("Technical report") else abstract), keys, A["email"], A["email"])
    bib = "\n\\bigskip\\begin{center}\\rule{0.5\\linewidth}{0.4pt}\\end{center}\n\\renewcommand{\\refname}{\\vspace{-2.5em}}\n\\begin{thebibliography}{99}\\footnotesize\\raggedright\\setlength{\\itemsep}{1pt}\n"+"\n".join(refs)+"\n\\end{thebibliography}\n\\end{document}\n"
    path.write_text(HEAD+top+"\n".join(b.replace("%NOTE\n", "") for b in body)+bib, encoding="utf-8")

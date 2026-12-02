from app import ask

def normalize(s):
    s = (s or "").lower()
    for ch in ("\u2010", "\u2011", "\u2012", "\u2013", "\u2014"):   # fancy hyphens and dashes
        s = s.replace(ch, "-")
    s = s.replace("\u2019", "'").replace("\u2018", "'")             # curly quotes
    return s

tests = [
    
    {"q": "What should you check after installing WordPress?",
     "keywords": ["https", "backup"], "in_doc": True},
    {"q": "Who won the 2018 football World Cup?",
     "keywords": [], "in_doc": False},
    {"q": "How wordpress website works?",
     "keywords": ["web server", "theme", "plugin"], "in_doc": True},
    {"q":"What are the wordpress setting?",
     "keywords": ["general", "writing", "permalink"], "in_doc": True},
    {"q": "What is page builder",
     "keywords": ["page builder", "build structure", "template"], "in_doc": True},  
    {"q": "Can we make ecommerce website? and how? ",
     "keywords": ["woocommerce", "products", "payment"], "in_doc": True},
    {"q": "what are the basic steps for wordpress development",
     "keywords": ["html and css", "php", "hook"], "in_doc": True},
    {"q": "What is a custom post type in WordPress and why would you use it?",
     "keywords": [" post type", "custom"], "in_doc": True},
    {"q": "Is wordpress secure?",
     "keywords": ["use https", "backup", "role"], "in_doc": True},
    {"q": "what is the current GDP",
     "keywords": [], "in_doc": False},
    {"q": "What is the today's weather forecast",
     "keywords": [], "in_doc": False},
    {"q": "Who is the current PM of india",
     "keywords": [], "in_doc": False},
    {"q": "Do we need database for setting wordpress",
     "keywords": ["database", "sql"], "in_doc": True},
    {"q": "What should you keep in mind while migrating a wordpress site",
    "keywords": ["backup", "url", "dns"], "in_doc": True},
    {"q": "what does a complete wordpress backup include?",
     "keywords": ["database", "wp-content", "wp-config"], "in_doc": True},
    {"q": "How to improve performance of website",
     "keywords": ["optimization", "caching", "minify"], "in_doc": True},
    {"q": "what are the SEO fundamental",
     "keywords": ["seo", "alt text"], "in_doc": True},
    {"q": "How to troubleshoot wordpress website",
     "keywords": ["troubleshoot", "internal server error"], "in_doc": True},
    {"q": "What is the checklist of website launch ",
     "keywords": ["tablet layouts", "hosting account"], "in_doc": True},
    {"q": "How to do domain installation",
     "keywords": ["domain", "dns"], "in_doc": True} ,
    {"q": "who is the winner of womens cricket match",
     "keywords": [], "in_doc": False},
    {"q": "how page differ from post",
     "keywords": ["posts vs pages", "content"], "in_doc": True},
    {"q": "How to select themes design",
     "keywords": ["website design", "theme"], "in_doc": True},
    {"q": "what are the benefits of elementor builder",
      "keywords": ["elementor", "builder"], "in_doc": True},
    {"q": "what is the use of plugin ",
     "keywords": ["extension", "functionality"], "in_doc": True},
    {"q": "What is the current gold rate",
     "keywords": [], "in_doc": False}   


    # add 7-17 more
]

retrieval_hits = answer_ok = refusal_ok = 0
in_doc_count = sum(t["in_doc"] for t in tests)
out_doc_count = len(tests) - in_doc_count

for t in tests:
    answer, chunks = ask(t["q"])
    answer_l = normalize(answer)
    chunks_l = normalize(" ".join(chunks))

    if t["in_doc"]:
        kws = [k.lower() for k in t["keywords"]]
        in_chunks = [k for k in kws if k in chunks_l]
        in_answer = [k for k in kws if k in answer_l]

        hit = len(in_chunks) * 2 >= len(kws)    # at least half found
        ok = len(in_answer) * 2 >= len(kws)
        retrieval_hits += hit
        answer_ok += ok

        missing = [k for k in kws if k not in answer_l]
        print(f"[{'OK ' if ok else 'FAIL'}] retrieval={'yes' if hit else 'no'} | {t['q']}")
        if not ok:
            print("       answer:", repr((answer or "")[:300]))
    else:
        refused = "don't know" in answer_l or "do not know" in answer_l
        refusal_ok += refused
        print(f"[{'OK ' if refused else 'FAIL'}] should refuse | {t['q']}")
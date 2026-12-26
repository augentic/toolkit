# Documentation rules

These rules apply where a repository's own rules for its docs say nothing.
Cite one by its number. A page is any file a user reads to learn the
software: a file in the docs folder, a README, or an example.

1. A change that alters what a page says updates that page in the same
   change. A page corrected later is wrong in between, and nothing prompts
   anyone to correct it.
2. Each page is one kind. A tutorial teaches by doing. A how-to guide
   solves one task. An explanation gives background and reasons. Reference
   states facts to look up. A page that mixes kinds serves none of its
   readers well. This is the Diátaxis scheme.
3. Each page covers one topic or task, with the most important content
   first and headings a reader can scan.
4. Use plain language. Use the repository's glossary for its terms, and
   define any other term where it first appears. Never invent a term: a
   reader cannot look it up.
5. Keep only what the reader of that page needs, and lose no coverage.
   What leaves one page lands on another, usually reference.
6. Lead the reader from simple use to comprehensive use. A first page
   needs no knowledge of the rest, and each page links to the next step.
7. Check every statement about behaviour against the code itself, not
   against memory or another page. An example is one the repository can
   compile or run, wherever it has a way to.
8. Behaviour a user can observe, such as a setting, a command, an error or
   a default, is stated on a page in the change that adds or alters it.
   Behaviour that no page states can be learned only from the code, and
   nothing later prompts anyone to write it down.

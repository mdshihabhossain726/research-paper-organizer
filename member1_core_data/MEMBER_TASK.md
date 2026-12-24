# Member 1 — Core Data & Security: Database, Login/Auth, Images, Keywords, Math formatter

**Python lines (test shoho): ~1114**

Tumi project-er *foundation* banaccho: data kothay save hoy (SQLite), image kivabe import hoy, keyword kivabe auto-suggest hoy, ar `[math]` formula text-ke shundor math-e convert kora.

## Folder-er file

- `database.py`
- `auth.py`
- `images.py`
- `keywords.py`
- `mathfmt.py`
- `tests/test_database.py`
- `tests/test_auth.py`
- `tests/test_images.py`
- `tests/test_keywords.py`
- `tests/test_mathfmt.py`

## Ki ki kaj kore

| File / part | Ki kore |
|---|---|
| `database.py` | `DatabaseManager`: notes table, add/update/get/delete/search. `keywords` + `user_id` column migration, `users` table, per-user notes (ekjoner note onno jon dekhe na). Search-e `%` `_` escape. `get_data_directory()` = DB ar images kothay thakbe. |
| `auth.py` | **Login system-er backend**: `AuthManager` (register / authenticate / change_password), PBKDF2-SHA256 password hash + random salt, 5 bhul password-e 30 sec lock, validation. Password kokhono plain text-e save hoy na. |
| `images.py` | `import_image()` (file copy + unique naam), `markdown_for_image()`, `resolve_image_path()`, `is_image_file()`. |
| `keywords.py` | `extract_keywords()` — stop-word bad diye frequency + bigram diye keyword ber kore. `keywords_from_string/keywords_to_string`. |
| `mathfmt.py` | Formula → HTML (`math_html`) ar plain unicode (`math_plain`, Word-er jonno). `^` power, `_` index, `sqrt()`, `a/b`, `sum_(i=1)^n`, Greek naam. Recursive parser (`_parse_seq/_parse_term/_parse_chain`). |

## Main function / class

- `database.py`: `DatabaseManager`, `get_data_directory`
- `auth.py`: `AuthError`, `hash_password`, `validate_username`, `validate_password`, `password_strength`, `AuthManager`
- `images.py`: `is_image_file`, `import_image`, `markdown_for_image`, `resolve_image_path`
- `keywords.py`: `extract_keywords`, `keywords_to_string`, `keywords_from_string`
- `mathfmt.py`: `math_html`, `math_plain`

## Onno member-er sathe connection

Kono onno member-er file lage na. Member 3 (shortcodes) mathfmt call kore, Member 5 (Word export) `math_plain` use kore.

## Chalano / test

Project root theke (`research-paper-organizer/` folder):

```
python main.py          # pura app
python run_tests.py 1      # sudhu tomar part-er test
python run_tests.py        # shob test
```

## Checklist

- [ ] Nijer file gulo porba, shob function-er kaj bujhba
- [ ] Test chalie dekhba pass
- [ ] Ekta chhoto change korba ar test-o add korba
- [ ] Viva prosno-r uttor ready rakhba

## Viva prosno

- SQLite keno use korechi? (server lage na, ekta file-e data thake)
- Foreign key / ON DELETE CASCADE ki?
- Keyword extraction algorithm bujhao (tokenize → stop-word remove → count → bigram).
- Search-e LIKE escape keno dorkar?
- Formula parser kivabe `a/b` ke fraction banay? (recursive parsing)
- Password keno hash kore rakhi? Salt ki? PBKDF2 keno? (rainbow table, brute force slow)
- Wrong password ar unknown user-e ek-i message keno? (user enumeration atkano)

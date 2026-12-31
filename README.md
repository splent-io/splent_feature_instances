# splent_feature_instances

One installation, several products of the same kind, each on its own: a course, an edition of a congress, a client.

Each instance has its database, its files, its accounts and its settings, and answers at its address (`/2026`, `/2027`). None knows of another. The framework does it (`splent_framework.instances`); this feature is the page where an administrator creates the next one, chooses which is the current one and closes the others.

```toml
[tool.splent.config]
SPLENT_INSTANCES = true
```

- The first one is made in the terminal: `python -m splent_framework.instances create 2026 "Course 2026/2027"`.
- Whoever creates another is its administrator there, with the password they have now. Nothing else goes from one to the next.
- One that is closed is only read.
- An administrator of any of them sees the whole list. Only one of the current one changes it.
- A database that already has accounts is not taken.
- The user of the database has to be able to create the ones that start with the name of the product's:

```sql
GRANT ALL PRIVILEGES ON `product\_db\_%`.* TO 'user'@'%';
```

# OpenAI_mcpfs

A small, stdlib-only take on the "mcpfs" pattern: MCP servers are presented as a
directory tree so an agent with a shell discovers tools lazily with `ls`, `rg`
and `cat` instead of loading every tool schema up front.

This is a directory *renderer*, not a FUSE mount. It is independent of the
`homecmd` package and is not an official OpenAI project.

```text
<out>/<server>/README.md     index of tools
<out>/<server>/<tool>.md     description + input JSON schema
<out>/<server>/<tool>        executable; takes a JSON object argument
```

## Usage

Requires Python 3.11+. Run from this directory (or put it on `PYTHONPATH`).

```bash
cp mcpfs.example.json mcpfs.json     # edit the server command and allow_tools
python -m mcpfs sync --config mcpfs.json --out ./mnt
cat mnt/filesystem/README.md
./mnt/filesystem/list_directory '{"path": "/path/to/allowed/directory"}'
python -m mcpfs call --config mcpfs.json filesystem list_directory '{"path": "."}'
```

## Safety

- Only servers listed in the config are started; there is no caller-chosen command.
- `allow_tools` limits both what is rendered and what `call` will run.
- Server-supplied tool names are sanitised to a single path component, so a
  hostile name cannot write outside the output directory.
- Tool descriptions come from the server and are untrusted text.

## Tests

```bash
python -m pytest tests
```

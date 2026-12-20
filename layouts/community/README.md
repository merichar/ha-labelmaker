# Community Layouts

Layouts that people have made for their own switches, receptacles, remotes, breakers and other things. To use one, copy its YAML file to `/config/labelmaker/layouts/`.

To share a layout, fill out the [layout form](https://github.com/merichar/ha-labelmaker/issues/new?template=layout.yml) or open a pull request with these files:

- **`<id>.yaml`:** the layout, named after its `id`. The [design document](../../DESIGN.md#layouts) describes the fields.
- **`<id>.png`:** a preview, made with `scripts/render.py`.

Say in the pull request what the layout fits and what you made the decal with, such as vinyl or 24 mm tape. Cut or print the decal and check the fit first.

This command checks the layout and makes the preview:

```bash
python scripts/render.py layouts/community/<id>.yaml layouts/community/<id>.png <part>.<slot>=lamps,sofa
```

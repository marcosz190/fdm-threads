# Contributing

Thanks for helping. The most useful things right now:

1. **Print reports.** Print `examples/clearance_test.py` on your machine and tell us which nut fit, using the "Print report" issue form. Loose and tight results are just as useful.
2. **Other tooth shapes and sizes**, with a test that checks the part is manifold and that mating parts do not overlap.
3. **Bug fixes and docs.**

## Development

```bash
git clone https://github.com/marcosz190/fdm-threads
cd fdm-threads
pip install -e .
python -m unittest -v
```

The only dependencies are numpy and manifold3d, and it should stay that way.

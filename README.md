# KingSight

KingSight estimates what King County homes sold for in the May 2014–May 2015 market. A map lists the held-out sales. Two models estimate each home: a property-feature model (XGBoost) and a neighborhood-graph model. The figures are historical estimates, not today’s prices.

The live site is [kingsight.vercel.app](https://kingsight.vercel.app). It runs the interface on built-in demo homes. The trained models run locally, with the API.

## Result

On 2,162 held-out sales (80/10/10 split, seed 42), the property-feature model has the lower error. Neighbor averages barely move it. The graph model, trained without test homes in the graph, is farther off. Latitude, longitude, and the dataset’s neighbor-size fields already carry most of the location signal.

| Model | R² (log price) | Typical error |
|---|---:|---:|
| Linear regression | 0.785 | $115,995 |
| XGBoost | 0.917 | $65,310 |
| XGBoost + neighbor averages | 0.918 | $65,045 |
| Graph, all homes in the training graph | 0.897 | $73,995 |
| Graph, inductive | 0.816 | $104,723 |

Slice breakdowns are in `artifacts/evaluation/report.json`. Regenerate them with `scripts/train_tabular.py`, `scripts/train_graph.py`, `scripts/evaluate_baselines.py`, and `scripts/evaluate_slices.py`.

## Interface

The landing page opens on one recorded sale and the property-feature estimate.

![Landing page: downtown Seattle at night across the water, beside demo property KC-1042, sold for $598,000, with a historical estimate of $639,055](docs/images/landing.png)

The explorer lists the 2,162 held-out sales and plots them on the map. Filters apply to both.

![Explorer: King County sales on a map, a filterable list, and the three steps to estimate a home](docs/images/explorer.png)

Compare both estimates. The held-out comparison is labeled as a test-set result, not a verdict on that one home.

![Property 9547205180 with a $694,849 property-feature estimate and the model comparison open](docs/images/estimate.png)

Homes are identified by dataset id, ZIP, and coordinates. The app does not show street addresses. Feature contributions describe the model. Connected homes are graph context, not comparable sales.

## Run locally

You need Python 3.13+, [uv](https://docs.astral.sh/uv/), and Node.js. The CSVs, the split, and the trained models are already in the repo.

```bash
uv sync
PYTHONPATH=src uv run python scripts/export_catalog.py
PYTHONPATH=src uv run uvicorn kingsight.api.main:app --port 8000
```

In another terminal:

```bash
cd app
npm install
VITE_DATA_MODE=api VITE_API_BASE_URL=http://127.0.0.1:8000 npm run dev
```

Open [http://127.0.0.1:5173](http://127.0.0.1:5173). `export_catalog.py` builds the SQLite catalog. It does not retrain the models.

To use demo homes instead, skip the Python commands and run `cd app && npm install && npm run dev`.

## Acknowledgements

- Sales: [House Sales in King County](https://www.kaggle.com/datasets/harlfoxem/housesalesprediction) by harlfoxem, May 2014–May 2015.
- Basemap: [OpenFreeMap](https://openfreemap.org/) Positron, from [OpenStreetMap](https://www.openstreetmap.org/copyright). © OpenStreetMap contributors.
- Models: [XGBoost](https://xgboost.readthedocs.io/) and a small message-passing network on [PyTorch](https://pytorch.org/).

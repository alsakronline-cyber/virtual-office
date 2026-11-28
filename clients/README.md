# Virtual Office Client Case Folders

Each client engagement receives a standardized folder under `clients/<client-slug>/<case-id>/`:

```text
clients/
  _template/
    case-brief.md
    budget-agreement.md
    deliverables/
    assets/
    reports/
  <client-slug>/
    <case-id>/
      case-brief.md
      budget-agreement.md
      deliverables/      # Synced AI research, strategy, task plan, draft, QA outputs
      assets/            # Google Flow media assets & exports
      reports/           # Analytics & final executive report
```

## Create or Sync a Case Folder
```bash
# Scaffold an empty folder from template
python scripts/init_client_case.py --client "Acme Corp" --case C-20261128-101 --budget "$2,500" --timeline "3 weeks" --scope "B2B LinkedIn sprint"

# Scaffold AND pull all live AI stage outputs from https://n8n.alsakronline.com/office/api/overview
python scripts/init_client_case.py --client "Al Sakr Packaging" --case TEST-AI-002 --sync-from-live
```

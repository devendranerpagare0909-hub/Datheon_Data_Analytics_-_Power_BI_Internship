# Power Query imports

1. In Power BI Desktop, create a Text parameter named `DataFolder`. Set its current value to the absolute path of this project's `powerbi/data` folder.
2. Create a blank query for each `.pq` file, naming it exactly after the file (for example `FactCustomers`).
3. Paste the file contents into Advanced Editor and apply.
4. Load all tables, then create relationships from `model.json`.

The scripts are UTF-8 CSV imports with explicit types. They are generated and structurally checked, but were not executed in Power BI Desktop because Desktop is unavailable in this environment.

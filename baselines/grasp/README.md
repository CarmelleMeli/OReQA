### Running Grasp on the dataset
1. Install your own instance of Grasp by following the documentation at https://github.com/ad-freiburg/grasp.
2. Set the `GRASP_URL` environment variable to point to your Grasp instance, for example:
   ```bash
   export GRASP_URL="http://localhost:8000/run"
   ```
   If required, set the `GRASP_USER` and `GRASP_PASSWORD` environment variables, for example:
   ```bash
   export GRASP_USER="your_username"
   export GRASP_PASSWORD="your_password"
   ```
3. Run the Grasp scripts with the appropriate dataset, for example for the sparql-qa task (qald and kgqa_gen):
   From the project root directory
   ```bash
   python baselines/grasp/grasp_sparql_qa.py --dataset qald
   ```
   for the general-qa task (ifqa and wildgraphbench):
   ```bash
   python baselines/grasp/grasp_general_qa.py --dataset ifqa
   ```
The output will be save in data/results/{dataset}/grasp.jsonl.
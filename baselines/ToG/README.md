# Running ToG

Our implementation is adapted from the [KGQAGen](https://github.com/liangliang6v6/KGQAGen) repository which builds upon the [original ToG repository](https://github.com/GasolSun36/ToG) with minor modifications for compatibility to use the Online Wikidata query service. 

Run the following script to run ToG on your desired dataset:
```bash
bash baselines/ToG/src/my_run.sh
```

This script run the ToG main script with the specified parameters. You will need to modify the dataset argument in the script to your desired dataset.

For this experiment, we use the wikidata query service availaible at [https://query-next.wikidata.org/sparql](https://query-next.wikidata.org/sparql). This service can be modified by editing the URL listed in the src/server_urls.txt file.
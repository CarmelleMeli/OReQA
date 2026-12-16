# Annotation prompt — first annotation of the full corpus (V1 labels)

Model: Claude Opus 5.5, claude.ai web interface, new conversation (no prior context).
Attachment: an Excel workbook whose `dev_guidelines_v1` sheet contains guidelines v1 (see `guidelines_v1.md`), with the questions of the corpus.
Output: openness label and reasoning-type labels per question. A harmonisation pass then made labels consistent across similar questions.

The prompt text is the same for the V1 and V2 runs; only the guidelines in the attached guidelines sheet differ (v1 here, v2 for V2). It is reproduced verbatim below, including its original typos.

---

You are an expert in question analysis for question answering systems.
Your task is to classify all the questions in the attached Excel file based on their degree of openness and the type(s) of reasoning required to answer it. 
Use the guidelines and the decision rules in the "dev_guidelines_v1" tab and use the content of annot_Claude_run2 tab. 

Availabe labels: 

For **the openness of the question (single label classification)**

|     |     |     |
| --- | --- | --- |
| Label | Description | Example |
| Closed-ended | To obtain specific and precise information | On which island is the Indonesian capital located? <br><br> In how many countries has IKEA been established? |
| Open-ended | Required a more detailed and crafted response | How did the U.S. share of global energy consumption in 2022 relate to its proportion of the world's total inhabitants for that year? <br><br> What are the recommended public health and personal measures for preventing the transmission of COVID-19? |

For **The Reasoning type (multi-label classification)**

|     |     |     |
| --- | --- | --- |
| Label | Description | Examples |
| Simple lookup/Factual | Can be answered with a straightforward fact extracted from a context | In which country is Oberirrach? |
| Multi-hop | Require connecting different pieces of information and put them together | Which city that borders both Biombo Region and Oio Region serves as the capital of a country whose official language is Portuguese? <br><br> If all the sketches from the DVD release of Movie 43 had been included in its theatrical release, which actress would have appeared in the theatrical version?  |
| Temporal | Require to consider temporal constraints | As of 2024, what figure represented the midpoint for the age distribution of the populace in the United States? <br><br> If the issue where Tony is hospitalized had been published five issues later, which issue number would it be? |
| Data analytics | Require data operations or aggregations such as counting, filtering, ranking | How many rivers are in or next to the U.S. state where cage the elephant is from? <br><br> Regarding the 2020-2021 academic period, what was the average annual expenditure on a public K-12 pupil in the United States, and how did that spending level rank internationally? |
| Comparison | Require to align several entities based on common attributes | Considering that the United States' healthcare expenditure is the highest in the world, both per person and as a share of its economy, how do its medical results measure up against those of comparable nations? <br><br> Are brooke raboutou and colin duffy from same state of the usa? |
| Exploratory/Descriptive | Provide a description about a concept | Characterize the economic system of the U.S. <br><br> In order to gain a fuller picture of the virus's effect, what action did the World Health Organization suggest for China on January 16th? |
| Analysis | Require to analyse, interprete differents facts to provide an explanation | How did the U.S. share of global energy consumption in 2022 relate to its proportion of the world's total inhabitants for that year? <br><br> How have diverse cultural traditions and technological advancements shaped the development of popular music in the United States? |
| Synthesis | Require to bring together several pieces of information to provide a broader understanding | What are the main risk factors associated with the development of basal cell carcinoma? <br><br>Provide an overview of the United States population, including its total size, distribution among the most populous states, and key social metrics. |
| Hypothesis | Involve courterfactual or speculative reasoning, or a creative generation | if Los Angeles was on the east coast of the U.S., what would be the time difference between Los Angeles and Paris? <br><br> Rewrite the events surrounding Hippolytus as a news report. |

**Rules for classification:**
    * For each question, add the corresponding openness type and the corresponding the reasoning type(s).
- A question may require one or multiple reasoning types so select every label that applies. However, a question can just have one openness type. 
- Only use the label names listed above, spelled exactly as shown and in the same other as provided when there are multiple labels.
- There are constraints regarding labels combinaison: 
    * A question cannot be both 'Closed-ended' and ('Exploratory/Descriptive' or 'Analysis' or 'Synthesis').
    * A question cannot be both 'Open-ended' and 'Simple lookup/Factual'.
    * A question cannot be both 'Simple lookup/Factual' and ('Multi-hop' or 'Comparison' or 'Exploratory/Descriptive' or 'Analysis' or 'Synthesis' or 'Hypothesis').
- Provide a string for openness label and an array for reasoning types, for example: ['Multi-hop', 'Temporal']

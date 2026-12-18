# Procurement Spend Analyzer

A Python tool that cleans messy purchase-order data and answers four questions a procurement team cares about:

1. **Where does our money go?** ABC analysis of suppliers, materials and categories
2. **Where are we overpaying?** Orders priced well above the material's median price
3. **Who is buying off-contract?** Spend with suppliers that are not on the approved list (maverick buying)
4. **Do we depend too much on one supplier?** Flags any supplier with more than 30% of total spend (concentration risk)

![dashboard](images/dashboard.png)
**Live demo:** https://kashish-spend-analyser.streamlit.app

## Key findings (sample data)


- **spend is concentrated:** 5 out of 8 suppliers make up to 84% of total spend (A-class), and the other 3 share the rest of total spend.
- **off contract buying is high :** since about 20% of spend goes to suppliers that are not on approved list for example, QuickParts ends  up in A-class supplier because it alone gets 15.5% of all spend even though it is not on the approved list.
- **Overpriced orders:** orders priced more than 25% above the usual (median) price add up to about 15,700 euro in overpaymen.
- **supplier dependency risk :** a company should not be depended on one supplier because what if there is a delivery issue, company might have to go through loss just because of it and in this case Siemens AG receives 31% of total spend which is above 30% limit 

## what I learned 
- Real data is messy as suppliers can be spelled in four different ways and prices can use German decimal commas system.
- using median as it is said to be fairer beacause it is not pulled by outliers whereas average is. 
- setting up the environment : on windows pip was not recognized because python wasn not on the path . I solved it by running everything through the python launcher 
- **Next step :** connect it to real ERP data  

## What the cleaning step handles

- Duplicate purchase orders
- The same supplier spelled several ways (`Bosch GmbH`, `BOSCH GMBH`, `bosch`)
- German decimal commas in prices (`12,50` → `12.50`)
- Missing prices and cost centers

## How to run

```bash
pip install -r requirements.txt
python generate_data.py      # creates the sample dataset in data/
python analyzer.py           # prints the analysis in the terminal
streamlit run app.py         # opens the dashboard in your browser
```

## Tech stack

Python · pandas · Plotly · Streamlit

## Project structure

```
generate_data.py   creates a realistic sample dataset with data-quality problems
analyzer.py        cleaning, ABC analysis, price variance, maverick buying
app.py             Streamlit dashboard
data/              sample CSVs
```

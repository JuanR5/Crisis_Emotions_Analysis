folder	files	records	links
COVID19positive.submissions	13 (2020-03 … 2021-03)	37,332 posts	
COVID19positive.comments	13	380,196 comments	97.8% resolve to a post in the data
COVID19_support.submissions	14 (2020-02 … 2021-03)	9,321 posts	
COVID19_support.comments	14	110,477 comments	97.2% resolve to a post in the data

Thread sizes. Median 5 comments per post, 90th percentile 19, maximum 1,110 comments. About 4.5k posts have no comments.
Noise.
4,936 + 1,459 posts are [removed], [deleted] or empty.
34k AutoModerator bot comments, almost all in COVID19positive.
About 10.5k [removed]/[deleted] comments.







python3 organize_data.py --batch 2 --items 100 --seed 42 [--subreddit COVID19positive COVID19_support]
                         [--max-comments 50] [--min-comments 1] [--csv] [--raw DIR] [--out DIR]
python3 organize_data.py --batch 2 --export-csv   # re-export CSVs from an existing batch_2.json, labels included
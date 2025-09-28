# Simple advisor logic and scoring for the mini-game.
def score_investments(investments):
    # Example ranking based on risk (lower risk -> higher base score) and name length
    scored = []
    for inv in investments:
        score = max(0, 10 - inv.get('risk', 5)) + (len(inv.get('name','')) % 5)
        scored.append({**inv, 'score': score})
    # sort descending
    scored.sort(key=lambda x: x['score'], reverse=True)
    return scored

def advisor_suggestion():
    # Returns simple static suggestions that could be replaced with real logic
    return [
        {'title': 'Diversify', 'text': 'Do not put all funds in a single asset.'},
        {'title': 'Review Fees', 'text': 'Low-fee ETFs often outperform high-fee active funds.'}
    ]

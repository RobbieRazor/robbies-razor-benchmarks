"""Run this example locally with python3 example.py."""
from razor_guard import razor_guard

@razor_guard(logic_version='return-eligibility-v1',
             dependency_keys=('policy.return_window','policy.receipt_required'),
             audit_rate=0.10, max_entries=256, min_calls=64)
def next_action(ticket, terms):
    if terms['policy.receipt_required'] and not ticket['has_receipt']:
        return 'ask for receipt'
    if ticket['days_since_delivery'] > terms['policy.return_window']:
        return 'outside window'
    return 'eligible'

if __name__=='__main__':
    ticket={'days_since_delivery':9,'has_receipt':False}
    terms={'policy.return_window':30,'policy.receipt_required':True}
    print(next_action(ticket,terms))
    print(next_action(ticket,terms))
    terms['policy.receipt_required']=False
    print(next_action(ticket,terms))
    print(next_action.guard.info())

# ISO 20022 status reason codes

Synthetic reference for learning purposes. Reason codes appear in pacs.002 status reports (RJCT) and in pacs.004 returns.

## AC01 - Incorrect account number

The creditor account number is wrong or does not exist at the receiving bank. Ask the payer to confirm the account with the beneficiary. Our hub reports this as error E2050. Never retry unchanged.

## AC04 - Closed account

The creditor account existed but has been closed. The payment cannot be credited. Our hub reports it as E2050. The customer must get new account details from the beneficiary before paying again.

## AC06 - Blocked account

The creditor account is blocked by the receiving bank, for example by a court order or for fraud reasons. We are not told why. Tell the payer the receiving bank could not credit the account and that they should contact the beneficiary.

## AM04 - Insufficient funds

The debtor account did not have enough funds at execution time. Our hub reports this as E3050. Retry only at the customer's request once funds are available.

## AM05 - Duplication

The receiving bank believes this payment duplicates one it already received. Compare end-to-end references before taking any action. Our own duplicate check reports E4010 before the payment leaves the bank.

## BE04 - Missing creditor address

The creditor's postal address is missing, which some cross-border corridors require. The payment must be corrected and submitted again with the address. Our hub reports it as E7003.

## FF01 - Invalid file format

The message failed schema validation at the receiver. Our own validation normally catches this first as E7003. Repeated FF01 rejects point to a defect in message generation.

## MS03 - Reason not specified

The receiving agent rejected the payment without giving a reason. Open an investigation (camt.027) with the receiving bank before telling the customer anything specific.

## RC01 - Invalid bank identifier

The BIC of the beneficiary bank is wrong or not reachable in the scheme. Check the BIC directory, then ask the payer to confirm the bank details.

## TM01 - Cut-off time

The payment arrived after the receiving scheme's cut-off. It will be executed on the next business day. Our hub reports this as E6020.

Electronic signature of the school contracts with the OCA `sign_oca`, in place
of Clicksign.

- The **contract template** gets a **Sign Template** (a `sign_oca` template of
  the model *Contract*, with the PDF of the contract and the signature boxes).
- The contract gets the button **Send for Signature**: it creates the sign
  request from that template and sends it. The roles **School** (the partner of
  the contract) and **Bookfair** (the partner of the company) come with the
  module; the signers of other roles come from the role setup.
- A smart button lists the requests of the contract, and the contract shows its
  **Signature** state (Not Sent, Waiting for Signature, Signed) and the date it
  was signed, with filters and group by in the search.
- When everyone has signed, the signed PDF is attached to the contract and
  posted on its chatter.

A new request cannot be sent while another one is waiting; cancel it first.

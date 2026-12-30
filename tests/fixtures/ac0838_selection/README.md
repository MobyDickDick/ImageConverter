These are competing native SVG candidates from the failed AC0838_M Linux run:
https://github.com/MobyDickDick/ImageConverter/actions/runs/52393726946/job/162064671535
Artifact pytest-extended-4 (18091164821), source head 427c9dcab.

complete.svg: validated candidate f485ca8dd96a5a817f9d7249bca1ce3f0efb9f171f93e2da1e6f30a74194bc3f.
lower_mae_draft.svg: final converted_svgs/AC0838_M.svg.
Both meet pixel quality; only complete.svg passes full vector quality against
the original archived image. Fixtures reproduce the ranking fault independent
of which cooperative font search happens to complete first.

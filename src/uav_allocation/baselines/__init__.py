from .cbba import (
    ACBBA,
    CBBA,
    CBBA_ETC,
    QianFuOneShotLease,
    CBBA_Oracle,
    CBBA_ETC_Oracle,
    ACBBA_Oracle,
    QianFuOneShotLease_Oracle,
    DecentralizedCBBA,
    DecentralizedACBBA,
    DecentralizedQianFuLease,
)
from .greedy_auction import GreedyAuction
from .hungarian import HungarianAssignment
from .nearest import NearestFeasible

CENTRALIZED = {
    "nearest": NearestFeasible,
    "greedy": GreedyAuction,
    "hungarian": HungarianAssignment,
    "cbba": CBBA,
    "cbba_etc": CBBA_ETC,
    "acbba": ACBBA,
    "qian_fu_oneshot": QianFuOneShotLease,
    "cbba_oracle": CBBA_Oracle,
    "cbba_etc_oracle": CBBA_ETC_Oracle,
    "acbba_oracle": ACBBA_Oracle,
    "qian_fu_oneshot_oracle": QianFuOneShotLease_Oracle,
}

DECENTRALIZED = {
    "decentralized_cbba": DecentralizedCBBA,
    "decentralized_acbba": DecentralizedACBBA,
    "decentralized_qian_fu_lease": DecentralizedQianFuLease,
}

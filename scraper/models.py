from dataclasses import asdict, dataclass, field


@dataclass
class Player:
    name: str
    side: str
    kills: int
    shots: int
    role: str
    deaths: int
    team_kills: int

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Mission:
    url: str
    name: str
    type: str
    date: str
    map: str
    author: str
    duration: str
    bluefor: int
    redfor: int
    greenfor: int
    total: int
    players: list[Player] = field(default_factory=list)

    def add_player(self, player: Player) -> None:
        self.players.append(player)

    def to_dict(self) -> dict:
        return asdict(self)
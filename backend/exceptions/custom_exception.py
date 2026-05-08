class DuplicateBedException(Exception):
    def __init__(self, bed_id: str) -> None:
        self.bed_id = bed_id
        self.message = f"존재하는 침대명입니다. bed_id={bed_id}"
        super().__init__(self.message)

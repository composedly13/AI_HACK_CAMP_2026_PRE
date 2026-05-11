from fastapi import status


class AppException(Exception):
    def __init__(
        self,
        message: str,
        error_code: str,
        status_code: int,
    ) -> None:
        self.message = message
        self.error_code = error_code
        self.status_code = status_code
        super().__init__(message)


class DuplicateBedException(AppException):
    def __init__(self, bed_id: str) -> None:
        self.bed_id = bed_id
        super().__init__(
            message=f"이미 등록된 침대 ID입니다. bed_id={bed_id}",
            error_code="BED_DUPLICATE",
            status_code=status.HTTP_409_CONFLICT,
        )


class BedNotFoundByNodeException(AppException):
    def __init__(self, node_id: str) -> None:
        self.node_id = node_id
        super().__init__(
            message=f"해당 node_id에 연결된 침대가 없습니다. node_id={node_id}",
            error_code="BED_NOT_FOUND_BY_NODE_ID",
            status_code=status.HTTP_404_NOT_FOUND,
        )


class AlertNotFoundException(AppException):
    def __init__(self) -> None:
        super().__init__(
            message="조회할 알림이 없습니다.",
            error_code="ALERT_NOT_FOUND",
            status_code=status.HTTP_404_NOT_FOUND,
        )


class CsiLogSaveException(AppException):
    def __init__(self) -> None:
        super().__init__(
            message="CSI 로그 저장 중 오류가 발생했습니다.",
            error_code="CSI_LOG_SAVE_FAILED",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


class InvalidCsiPacketSizeException(AppException):
    def __init__(self) -> None:
        super().__init__(
            message="CSI 패킷 크기가 올바르지 않습니다.",
            error_code="CSI_PACKET_SIZE_INVALID",
            status_code=status.HTTP_400_BAD_REQUEST,
        )


class InvalidCsiPacketHeaderException(AppException):
    def __init__(self) -> None:
        super().__init__(
            message="CSI 패킷 헤더가 올바르지 않습니다.",
            error_code="CSI_PACKET_HEADER_INVALID",
            status_code=status.HTTP_400_BAD_REQUEST,
        )

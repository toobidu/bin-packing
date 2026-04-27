package com.example.javaservice.shipment.application.dto;

import java.time.LocalDate;

public record CreateShipmentCommand(
    String shipmentCode,
    String origin,
    String destination,
    LocalDate plannedDate
) {
}

package com.example.javaservice.shipment.application.dto;

import com.example.javaservice.shipment.domain.ShipmentStatus;

import java.time.Instant;
import java.time.LocalDate;
import java.util.UUID;

public record ShipmentView(
    UUID id,
    String shipmentCode,
    String origin,
    String destination,
    LocalDate plannedDate,
    ShipmentStatus status,
    Instant createdAt
) {
}

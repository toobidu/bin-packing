package com.example.javaservice.shipment.api.dto;

import com.example.javaservice.shipment.domain.ShipmentStatus;

import java.time.Instant;
import java.time.LocalDate;
import java.util.UUID;

public record ShipmentResponse(
    UUID id,
    String shipmentCode,
    String origin,
    String destination,
    LocalDate plannedDate,
    ShipmentStatus status,
    Instant createdAt
) {
}

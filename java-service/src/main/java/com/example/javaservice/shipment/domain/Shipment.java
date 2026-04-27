package com.example.javaservice.shipment.domain;

import java.time.Instant;
import java.time.LocalDate;
import java.util.UUID;

public class Shipment {
    private final UUID id;
    private final String shipmentCode;
    private final String origin;
    private final String destination;
    private final LocalDate plannedDate;
    private final Instant createdAt;
    private ShipmentStatus status;

    private Shipment(
        UUID id,
        String shipmentCode,
        String origin,
        String destination,
        LocalDate plannedDate,
        Instant createdAt,
        ShipmentStatus status
    ) {
        this.id = id;
        this.shipmentCode = shipmentCode;
        this.origin = origin;
        this.destination = destination;
        this.plannedDate = plannedDate;
        this.createdAt = createdAt;
        this.status = status;
    }

    public static Shipment createDraft(String shipmentCode, String origin, String destination, LocalDate plannedDate) {
        return new Shipment(
            UUID.randomUUID(),
            shipmentCode,
            origin,
            destination,
            plannedDate,
            Instant.now(),
            ShipmentStatus.DRAFT
        );
    }

    public void markScanning() {
        if (status != ShipmentStatus.DRAFT) {
            throw new IllegalStateException("Only draft shipment can move to scanning");
        }
        this.status = ShipmentStatus.SCANNING;
    }

    public UUID getId() {
        return id;
    }

    public String getShipmentCode() {
        return shipmentCode;
    }

    public String getOrigin() {
        return origin;
    }

    public String getDestination() {
        return destination;
    }

    public LocalDate getPlannedDate() {
        return plannedDate;
    }

    public Instant getCreatedAt() {
        return createdAt;
    }

    public ShipmentStatus getStatus() {
        return status;
    }
}

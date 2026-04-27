package com.example.javaservice.shipment.api.dto;

import jakarta.validation.constraints.FutureOrPresent;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;

import java.time.LocalDate;

public record CreateShipmentRequest(
    @NotBlank String shipmentCode,
    @NotBlank String origin,
    @NotBlank String destination,
    @NotNull @FutureOrPresent LocalDate plannedDate
) {
}

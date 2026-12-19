
import math


def validate_positive(value, name):
    if not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
        raise ValueError(f"{name} must be a positive number.")


def validate_non_negative(value, name):
    if not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
        raise ValueError(f"{name} cannot be negative.")


# 1. Power Calculator
def calculate_power(voltage, current):
    return voltage * current


# 2. Series Resistance
def calculate_resistance_series(resistors):
    if not resistors:
        raise ValueError("Enter at least one resistor.")

    for r in resistors:
        validate_non_negative(r, "Resistance")

    return sum(resistors)


# 3. Parallel Resistance
def calculate_resistance_parallel(resistors):
    if not resistors:
        raise ValueError("Enter at least one resistor.")

    for r in resistors:
        validate_positive(r, "Resistance")

    return 1 / sum(1 / r for r in resistors)


# 4. Frequency Calculator
def calculate_frequency(time_period):
    validate_positive(time_period, "Time period")
    return 1 / time_period


# 5. Capacitor Charge
def calculate_capacitor_charge(capacitance, voltage):
    validate_non_negative(capacitance, "Capacitance")
    return capacitance * voltage


# 6. Capacitor Energy
def calculate_capacitor_energy(capacitance, voltage):
    validate_positive(capacitance, "Capacitance")
    return 0.5 * capacitance * voltage ** 2


# 7. Inductor Energy
def calculate_inductor_energy(inductance, current):
    validate_positive(inductance, "Inductance")
    return 0.5 * inductance * current ** 2


# 8. Inductive Reactance
def calculate_inductive_reactance(frequency, inductance):
    validate_positive(frequency, "Frequency")
    validate_positive(inductance, "Inductance")
    return 2 * math.pi * frequency * inductance


# 9. Capacitive Reactance
def calculate_capacitive_reactance(frequency, capacitance):
    validate_positive(frequency, "Frequency")
    validate_positive(capacitance, "Capacitance")
    return 1 / (2 * math.pi * frequency * capacitance)


# 10. Resonant Frequency
def calculate_resonant_frequency(inductance, capacitance):
    validate_positive(inductance, "Inductance")
    validate_positive(capacitance, "Capacitance")
    return 1 / (2 * math.pi * math.sqrt(inductance * capacitance))


# 11. Voltage Divider
def calculate_voltage_divider(voltage, r1, r2):
    validate_non_negative(r1, "R1")
    validate_non_negative(r2, "R2")

    if r1 + r2 == 0:
        raise ValueError("The total resistance must be greater than zero.")

    return voltage * r2 / (r1 + r2)

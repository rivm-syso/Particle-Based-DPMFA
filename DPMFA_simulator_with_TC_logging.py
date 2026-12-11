"""DPMFA 1.1 simulator that logs the transfer coefficients actually used.

This module provides :class:`SimulatorWithTCLogging`, a subclass of
``dpmfa.simulator.Simulator``.  It preserves the calculation sequence used by
``dpmfa==1.1`` while logging ``TC_used`` for every source-to-target
connection, Monte Carlo run, and model period. ``TC_used`` is the value in
``transfer.currentTC`` after the package has updated and adjusted all outgoing
transfer coefficients. It is therefore the value used to construct the DPMFA
flow matrix.

The package still draws uncertain transfer coefficients internally because
that is necessary to run the simulation, but this class does not retain a
second raw-drawn record. It also does not reconstruct transfer coefficients
from mass flows and does not make any additional random draws. It is written
specifically against the public interface and simulation order of
``dpmfa==1.1``.
"""

import logging as log
import math

import numpy as np
import numpy.linalg as la

from dpmfa import simulator as standard_simulator


class SimulatorWithTCLogging(standard_simulator.Simulator):
    """Run a DPMFA simulation and retain only the TCs actually used.

    Parameters are identical to ``dpmfa.simulator.Simulator``.

    Notes
    -----
    Records are stored internally as NumPy arrays with shape
    ``(number_of_runs, number_of_periods)``.  Dictionary keys are tuples:

    ``(source_compartment_name, target_compartment_name)``.
    """

    def __init__(
        self,
        runs,
        periods,
        seed=None,
        useGlobalTCSettings=True,
        normalizeTCs=True,
    ):
        super().__init__(
            runs,
            periods,
            seed,
            useGlobalTCSettings,
            normalizeTCs,
        )

        self._tc_used_record = {}
        self._tc_records_initialized = False
        self._tc_logging_complete = False

    @staticmethod
    def _as_scalar_tc(value, source_name, target_name, run, period, stage):
        """Convert a TC to one finite scalar and provide a useful error."""

        value_array = np.asarray(value)

        if value_array.size != 1:
            raise ValueError(
                "A transfer coefficient must contain exactly one numerical "
                "value.\n"
                f"Source compartment: {source_name}\n"
                f"Target compartment: {target_name}\n"
                f"Monte Carlo run: {run + 1}\n"
                f"Period index: {period}\n"
                f"Logging stage: {stage}\n"
                f"Observed shape: {value_array.shape}"
            )

        try:
            scalar_value = float(value_array.reshape(-1)[0])
        except (TypeError, ValueError) as error:
            raise TypeError(
                "A transfer coefficient could not be converted to a floating-"
                "point value.\n"
                f"Source compartment: {source_name}\n"
                f"Target compartment: {target_name}\n"
                f"Monte Carlo run: {run + 1}\n"
                f"Period index: {period}\n"
                f"Logging stage: {stage}\n"
                f"Observed value: {value!r}"
            ) from error

        if not np.isfinite(scalar_value):
            raise ValueError(
                "A non-finite transfer coefficient was encountered.\n"
                f"Source compartment: {source_name}\n"
                f"Target compartment: {target_name}\n"
                f"Monte Carlo run: {run + 1}\n"
                f"Period index: {period}\n"
                f"Logging stage: {stage}\n"
                f"Observed value: {scalar_value}"
            )

        return scalar_value

    def _initialize_tc_records(self):
        """Create empty run-by-period arrays for every model transfer."""

        if not hasattr(self, "flowCompartments"):
            raise RuntimeError(
                "The model has not been passed to the simulator. Call "
                "simulator.setModel(model) before runSimulation()."
            )

        self._tc_used_record = {}

        for compartment in self.flowCompartments:
            source_name = compartment.name

            for transfer in compartment.transfers:
                target_name = transfer.target.name
                flow_key = (source_name, target_name)

                if flow_key in self._tc_used_record:
                    raise ValueError(
                        "TC logging requires every source-to-target pair to be "
                        "unique, but more than one transfer was found for:\n"
                        f"Source compartment: {source_name}\n"
                        f"Target compartment: {target_name}"
                    )

                record_shape = (self.numRuns, self.numPeriods)

                self._tc_used_record[flow_key] = np.full(
                    record_shape,
                    np.nan,
                    dtype=float,
                )

        if not self._tc_used_record:
            raise RuntimeError(
                "No transfers were found in the model, so no TCs can be logged."
            )

        self._tc_records_initialized = True
        self._tc_logging_complete = False

    def _update_and_log_used_tcs(self, run, period):
        """Run the standard TC update and retain only the resulting TCs."""

        for compartment in self.flowCompartments:
            source_name = compartment.name

            # Use the original dpmfa 1.1 method. Internally, this first updates
            # each transfer and then applies the compartment's adjustment,
            # priority, remainder, and normalization rules.
            compartment.updateTCs(period)

            for transfer in compartment.transfers:
                target_name = transfer.target.name
                flow_key = (source_name, target_name)

                used_value = self._as_scalar_tc(
                    transfer.getCurrentTC(),
                    source_name,
                    target_name,
                    run,
                    period,
                    "after outgoing-TC adjustment",
                )

                self._tc_used_record[flow_key][run, period] = used_value

    def _validate_completed_tc_records(self):
        """Confirm that every expected TC value was logged."""

        missing_used = {
            flow_key: int(np.isnan(values).sum())
            for flow_key, values in self._tc_used_record.items()
            if np.isnan(values).any()
        }

        if missing_used:
            raise RuntimeError(
                "The simulation finished, but one or more transfer-coefficient "
                "records are incomplete.\n"
                f"Missing used values: {missing_used}"
            )

        self._tc_logging_complete = True

    def runSimulation(self):
        """Run the dpmfa 1.1 calculation while logging every TC."""

        self._initialize_tc_records()

        log.info("")
        log.info("Start Simulation with TC logging")
        log.info("Model: " + str(self.model.name))
        log.info("Seed Value: " + str(self.model.seed))
        log.info("Number of Simulation Runs: " + str(self.numRuns))
        log.info("Number of Periods: " + str(self.numPeriods))
        log.info("Progress (in percent):")

        current_step = 1
        step_size = math.ceil(self.numRuns / 100)
        current_step_run = math.ceil(step_size)

        for run in range(self.numRuns):

            # Preserve the initialization and sampling order of dpmfa 1.1.
            for compartment in self.flowCompartments:
                compartment.determineTCs(
                    self.useGlobalTCSettings,
                    self.normalizeTCs,
                )

            for inflow in self.inflows:
                inflow.sampleValues()

            for stock in self.stocks:
                stock.determineTCs(
                    self.useGlobalTCSettings,
                    self.normalizeTCs,
                )

            all_inflows = np.zeros(
                (len(self.compartments), self.numPeriods)
            )

            for period in range(self.numPeriods):
                self.current_period = period

                # Run the standard TC update and then log the final values that
                # will be used to construct the flow matrix below.
                self._update_and_log_used_tcs(run, period)

                for sink in self.sinks:
                    sink.updateInventory(run, period)

                for inflow in self.inflows:
                    target_index = self.compartments.index(inflow.target)
                    all_inflows[target_index, period] = (
                        all_inflows[target_index, period]
                        + inflow.getCurrentInflow(period)
                    )

                for stock in self.stocks:
                    local_releases = stock.releaseMaterial(run, period)

                    for local_release_compartment in local_releases:
                        target_index = local_release_compartment.compNumber
                        all_inflows[target_index, period] = (
                            all_inflows[target_index, period]
                            + local_releases[local_release_compartment]
                        )

                inflow_vector = all_inflows[:, period]

                flow_matrix = np.zeros(
                    shape=(
                        len(self.compartments),
                        len(self.compartments),
                    )
                )
                np.fill_diagonal(flow_matrix, 1)

                for compartment in self.flowCompartments:
                    for transfer in compartment.transfers:
                        flow_matrix[
                            transfer.target.compNumber,
                            compartment.compNumber,
                        ] = (
                            -transfer.getCurrentTC()
                            * compartment.immediateReleaseRate
                        )

                solution_vector = la.solve(
                    flow_matrix,
                    inflow_vector,
                )

                for compartment in self.compartments:
                    compartment.logFlow(
                        run,
                        period,
                        solution_vector[compartment.compNumber],
                    )

                for sink in self.sinks:
                    sink.storeMaterial(
                        run,
                        period,
                        solution_vector[sink.compNumber],
                    )

            if run == current_step_run:
                log.info(str(current_step) + ", ")
                current_step_run += step_size
                current_step += 1

        self._validate_completed_tc_records()

        log.info("")
        log.info("Simulation complete")
        log.info("Used transfer coefficients were logged.")
        log.info("")

    def _require_complete_logging(self):
        if not self._tc_records_initialized:
            raise RuntimeError(
                "TC records do not exist yet. Run runSimulation() first."
            )

        if not self._tc_logging_complete:
            raise RuntimeError(
                "TC logging is not complete. The simulation may still be "
                "running or may have stopped with an error."
            )

    def _copy_used_tc_records(self):
        """Return internal copies of all used TC run-by-period arrays."""

        self._require_complete_logging()

        return {
            flow_key: values.copy()
            for flow_key, values in self._tc_used_record.items()
        }

    @staticmethod
    def _records_as_dataframes(records, modelled_years):
        """Convert TC arrays to the DataFrame format used by Module 1."""

        import pandas as pd

        modelled_years = list(modelled_years)

        if not records:
            return {}

        first_record = next(iter(records.values()))
        number_of_runs, number_of_periods = first_record.shape

        if len(modelled_years) != number_of_periods:
            raise ValueError(
                "The number of supplied modelled years does not match the "
                "number of simulator periods.\n"
                f"Modelled years supplied: {len(modelled_years)}\n"
                f"Simulator periods: {number_of_periods}"
            )

        row_names = [
            f"TC (for Monte Carlo run {run + 1})"
            for run in range(number_of_runs)
        ]

        return {
            flow_key: pd.DataFrame(
                values.copy(),
                index=row_names,
                columns=modelled_years,
            )
            for flow_key, values in records.items()
        }

    def getTransferCoefficients(self, modelled_years):
        """Return the TCs used by DPMFA in Module 1's DataFrame format.

        Parameters
        ----------
        modelled_years : iterable
            The year labels corresponding to the simulated model periods.

        Returns
        -------
        dict
            Dictionary keyed by ``(from_compartment, to_compartment)``.
            Every value is a pandas DataFrame with Monte Carlo runs as rows
            and modelled years as columns.
        """

        used_records = self._copy_used_tc_records()
        return self._records_as_dataframes(used_records, modelled_years)

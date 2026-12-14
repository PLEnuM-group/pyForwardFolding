import pickle
from typing import Any

from .backend import Array, backend
from .binning import AbstractBinning

class AbstractFactor:
    """
    Abstract class representing a per-event factor.
    """

    def __init__(
        self,
        name: str,
        param_mapping: dict[str, str | float] | None = None,
    ):
        """
        Initialize the factor with a name and parameter mapping.

        Args:
            name (str): Identifier for the factor.
            param_mapping (dict, optional): Dictionary keyed by internal
                factor parameter name. Each value can be either:

                - a ``str``: rename — the parameter is exposed under this
                  name in the global parameter dictionary.
                - a numeric (``int`` or ``float``, but not ``bool``): fix —
                  the parameter is held at this constant value and is *not*
                  exposed in the analysis.

                Internal parameters not listed in the mapping keep their
                original name and remain exposed. If ``None`` (default), all
                factor parameters are exposed under their original names.
        """
        self.name = name
        self.param_mapping = param_mapping
        self.factor_parameters: list[str] = []

        # Split param_mapping entries into renames (str values) and fixed
        # constants (numeric values). Bools are explicitly excluded so that
        # accidental boolean entries are caught rather than silently
        # interpreted as 0/1 constants.
        if param_mapping is None:
            self._renames: dict[str, str] = {}
            self.fixed_factor_params: dict[str, float] = {}
        else:
            self._renames = {
                k: v for k, v in param_mapping.items() if isinstance(v, str)
            }
            self.fixed_factor_params = {
                k: float(v)
                for k, v in param_mapping.items()
                if isinstance(v, (int, float)) and not isinstance(v, bool)
            }

    @property
    def parameter_mapping(self) -> dict[str, str]:
        """
        Mapping of *fittable* factor parameters (internal name -> exposed
        name). Parameters that were fixed via ``param_mapping`` (numeric
        value) are excluded; parameters not listed in the mapping default to
        identity (internal name == exposed name).
        """
        result: dict[str, str] = {}
        for par in self.factor_parameters:
            if par in self.fixed_factor_params:
                continue  # fixed -> not exposed
            result[par] = self._renames.get(par, par)
        return result

    @property
    def exposed_parameters(self) -> list[str]:
        return list(self.parameter_mapping.values())

    def evaluate(
        self,
        input_variables: dict[str, Array | float],
        parameter_values: dict[str, float],
    ) -> Any:
        raise NotImplementedError

    def __repr__(self):
        """
        String representation of the AbstractFactor object.

        Returns:
            str: A string representation of the factor.
        """
        factor_type = type(self).__name__
        lines = []
        lines.append(f"{factor_type}: {self.name}")
        if self.factor_parameters:
            lines.append(f"  Parameters: {self.parameter_mapping}")
        return "\n".join(lines)

    def _repr_markdown_(self) -> str:
        """
        Markdown representation of the AbstractFactor object.

        Returns:
            str: A markdown representation of the factor.
        """
        return self.repr_markdown()

    def repr_markdown(
        self,
        indent_level: int = 0,
        bullet_style: str = "-",
        include_type_in_name: bool = True,
    ) -> str:
        """
        Configurable markdown representation of the AbstractFactor object as a list.

        Args:
            indent_level (int): The level of indentation (each level adds 2 spaces). Default is 0.
            bullet_style (str): Style for bullet points ("-", "*", "+"). Default is "-".
            include_type_in_name (bool): Whether to include factor type in the name. Default is True.

        Returns:
            str: A configurable markdown representation of the factor as a list.
        """
        factor_type = type(self).__name__

        indent = "  " * indent_level
        sub_indent = "  " * (indent_level + 1)
        sub_sub_indent = "  " * (indent_level + 2)

        lines = []
        if include_type_in_name:
            lines.append(f"{indent}{bullet_style} **{factor_type}** (`{self.name}`)")
        else:
            lines.append(f"{indent}{bullet_style} `{self.name}`")
            
        if self.factor_parameters:
            lines.append(f"{sub_indent}{bullet_style} Parameters:")
            for factor_param, exposed_param in self.parameter_mapping.items():
                lines.append(f"{sub_sub_indent}{bullet_style} `{factor_param}` → `{exposed_param}`")
        return "\n".join(lines)


class AbstractUnbinnedFactor(AbstractFactor):
    """
    Abstract class for factors that operate on unbinned data.
    """

    def __init__(self, name: str, param_mapping: dict[str, str] | None = None):
        """
        Initialize the unbinned factor with a name and parameter mapping.
        Args:
            name (str): Identifier for the factor.
            param_mapping (dict): Dictionary mapping factor parameter names to names in the parameter dictionary.
        """
        super().__init__(name, param_mapping)
        self.req_vars: list[str] = []

    @property
    def required_variables(self) -> list[str]:
        """
        Get the required variables for the unbinned factor.

        Returns:
            List[str]: A list of required variables.
        """
        return self.req_vars

    def evaluate(
        self,
        input_variables: dict[str, Array | float],
        parameter_values: dict[str, float],
    ) -> Array:
        raise NotImplementedError

    @classmethod
    def construct_from(
        cls: type["AbstractUnbinnedFactor"], config: dict[str, Any]
    ) -> "AbstractUnbinnedFactor":
        factor_type = config.get("type")
        if factor_type is None:
            raise ValueError(
                "Configuration must contain a 'type' key to identify the factor type."
            )
        factor_class = FACTORSTR_CLASS_MAPPING.get(factor_type)

        if factor_class is None:
            raise ValueError(f"Unknown factor type: {factor_type}")

        return factor_class.construct_from(config)  # type: ignore[attr-defined]

    def __repr__(self):
        """
        String representation of the AbstractUnbinnedFactor object.

        Returns:
            str: A string representation of the unbinned factor.
        """
        
        lines = super().__repr__().splitlines()  
        if self.required_variables:
            lines.append(f"  Required variables: {self.required_variables}") # type: ignore
        return "\n".join(lines)

    def _repr_markdown_(self) -> str:
        """
        Markdown representation of the AbstractUnbinnedFactor object.

        Returns:
            str: A markdown representation of the unbinned factor.
        """
        return self.repr_markdown()

    def repr_markdown(
        self,
        indent_level: int = 0,
        bullet_style: str = "-",
        include_type_in_name: bool = True,
    ) -> str:
        """
        Configurable markdown representation of the AbstractUnbinnedFactor object as a list.

        Args:
            indent_level (int): The level of indentation (each level adds 2 spaces). Default is 0.
            bullet_style (str): Style for bullet points ("-", "*", "+"). Default is "-".
            include_type_in_name (bool): Whether to include factor type in the name. Default is True.

        Returns:
            str: A configurable markdown representation of the unbinned factor as a list.
        """

        sub_indent = "  " * (indent_level + 1)
        sub_sub_indent = "  " * (indent_level + 2)

        lines = [AbstractFactor.repr_markdown(self, indent_level, bullet_style, include_type_in_name)]
        if self.required_variables:
            lines.append(f"{sub_indent}{bullet_style} Required variables:")
            for var in self.required_variables:
                lines.append(f"{sub_sub_indent}{bullet_style} `{var}`")
        return "\n".join(lines)


class AbstractBinnedFactor(AbstractFactor):
    """
    Abstract base class for factors that contribute to a binned expectation.
    This class should be inherited by specific implementations of binned factors.
    """

    def __init__(
        self,
        name: str,
        binning: AbstractBinning,
        param_mapping: dict[str, str] | None = None,
    ):
        """
        Initialize the AbstractBinnedFactor with a name, binning, and parameter mapping.

        Args:
            name (str): Identifier for the factor.
            binning (AbstractBinning): The binning strategy for this factor.
            param_mapping (Optional[Dict[str, str]]): Dictionary mapping factor parameter names to names in the parameter dictionary.
        """
        super().__init__(name, param_mapping)
        self.binning = binning

    @classmethod
    def construct_from(
        cls: type["AbstractBinnedFactor"],
        config: dict[str, Any],
        binning: AbstractBinning,
    ) -> "AbstractBinnedFactor":
        factor_type = config.get("type")
        if factor_type is None:
            raise ValueError(
                "Configuration must contain a 'type' key to identify the factor type."
            )
        factor_class = FACTORSTR_CLASS_MAPPING.get(factor_type)

        if factor_class is None:
            raise ValueError(f"Unknown factor type: {factor_type}")

        return factor_class.construct_from(config, binning)  # type: ignore[attr-defined]

    def repr_markdown(
        self,
        indent_level: int = 0,
        bullet_style: str = "-",
        include_type_in_name: bool = True,
    ) -> str:
        """
        Configurable markdown representation of the AbstractBinnedFactor object as a list.

        Args:
            indent_level (int): The level of indentation (each level adds 2 spaces). Default is 0.
            bullet_style (str): Style for bullet points ("-", "*", "+"). Default is "-".
            include_type_in_name (bool): Whether to include factor type in the name. Default is True.

        Returns:
            str: A configurable markdown representation of the binned factor as a list.
        """

        indent = "  " * indent_level
        sub_indent = "  " * (indent_level + 1)

        lines = [AbstractFactor.repr_markdown(self, indent_level, bullet_style, include_type_in_name)]
        lines.append(f"{indent}{bullet_style} Binning: {type(self.binning).__name__}")
        lines.append(f"{sub_indent}{bullet_style} Dimensions: `{self.binning.hist_dims}`")
        return "\n".join(lines)


def get_required_variable_values(
    factor: AbstractUnbinnedFactor,
    input_variable_values: dict[str, Array | float],
) -> dict[str, Array | float]:
    """
    Extract required variable values for a factor from the input dictionary.

    Args:
        factor (AbstractFactor): The factor requesting variables.
        input_variable_values (dict): Dictionary containing all available input variables.

    Returns:
        dict: Dictionary containing only the required variables for the factor.
    """
    req_vars = factor.required_variables
    return {var: input_variable_values[var] for var in req_vars}


def get_parameter_values(
    factor: AbstractFactor, parameter_dict: dict[str, float]
) -> dict[str, float]:
    """
    Extract parameter values for a factor from the parameter dictionary.

    Args:
        factor (AbstractFactor): The factor requesting variables.
        parameter_dict (dict): Dictionary mapping parameter names to values.

    Returns:
        dict: Dictionary containing only the exposed variables for the factor.
    """

    par_mapping = factor.parameter_mapping
    parameter_values = {
        factor_var_name: parameter_dict[par_name]
        for factor_var_name, par_name in par_mapping.items()
    }
    # Inject factor-level fixed parameters so evaluate() still sees them.
    parameter_values.update(factor.fixed_factor_params)
    return parameter_values


class PowerLawFlux(AbstractUnbinnedFactor):
    """
    Factor that applies a power law flux model.

    Parameters required by this factor are: `flux_norm` and `spectral_index`.
    Variables required by this factor are: `true_energy`.

    Args:
        name (str): Identifier for the factor.
        pivot_energy (float): Reference energy for the power law.
        baseline_norm (float): Baseline normalization factor.
        param_mapping (dict): Dictionary mapping factor parameter names to names in the parameter dictionary.
    """

    def __init__(
        self,
        name: str,
        pivot_energy: float,
        baseline_norm: float,
        param_mapping: dict[str, str] | None = None,
    ):
        super().__init__(name, param_mapping)

        self.pivot_energy = pivot_energy
        self.baseline_norm = baseline_norm

        self.factor_parameters: list[str] = ["flux_norm", "spectral_index"]
        self.req_vars: list[str] = ["true_energy"]

    @classmethod
    def construct_from(cls, config: dict[str, Any]) -> "PowerLawFlux":
        param_mapping = config.get("param_mapping", None)
        return PowerLawFlux(
            name=config["name"],
            pivot_energy=config["pivot_energy"],
            baseline_norm=config["baseline_norm"],
            param_mapping=param_mapping,
        )

    def evaluate(
        self,
        input_variables: dict[str, Array | float],
        parameter_values: dict[str, float],
    ) -> Array:
        input_values = get_required_variable_values(self, input_variables)
        exposed_values = get_parameter_values(self, parameter_values)
        true_energy = input_values["true_energy"]
        flux_norm = exposed_values["flux_norm"]
        spectral_index = exposed_values["spectral_index"]

        return (
            flux_norm
            * self.baseline_norm
            * backend.power(true_energy / self.pivot_energy, -spectral_index)
        )


class SignalMixture(AbstractUnbinnedFactor):
    def __init__(
        self,
        name: str,
        weight_keys: list[str],
        model_names: list[str],
        reference_model: str,
        normalize: bool = True,
        param_mapping: dict[str, str] | None = None,
    ):
        super().__init__(name, param_mapping)

        assert len(weight_keys) >= 2, "SignalMixture requires at least 2 models."
        assert len(model_names) == len(weight_keys), "model_names must match length of weight_keys."
        assert reference_model in model_names, f"reference_model '{reference_model}' not in model_names."

        self.model_names     = model_names
        self.reference_model = reference_model
        self.normalize       = normalize

        ref_idx       = model_names.index(reference_model)
        ordered_names = [n for n in model_names if n != reference_model] + [reference_model]
        ordered_keys  = [weight_keys[model_names.index(n)] for n in ordered_names]

        self.ordered_names = ordered_names
        self.n_models      = len(ordered_names)
        self.req_vars      = ordered_keys
        self.weight_keys   = ordered_keys

        # tot_phi + (N-1) kappas; kappa_i = N_i / N_ref directly
        self.factor_parameters = ["tot_phi"] + [
            f"kappa_{label}" for label in ordered_names[:-1]
        ]

    @classmethod
    def construct_from(cls, config: dict[str, Any]) -> "SignalMixture":
        return cls(
            name=config["name"],
            weight_keys=config["weight_keys"],
            model_names=config["model_names"],
            reference_model=config["reference_model"],
            normalize=config.get("normalize", True),
            param_mapping=config.get("param_mapping", None),
        )

    def _ratio_mix(self, kappas):
        """Direct ratio parametrization: kappa_i = N_i / N_ref."""
        denom = sum(kappas) + backend.array(1.0)
        r_non_ref = [k / denom for k in kappas]
        r_ref     = backend.array(1.0) / denom
        return r_non_ref + [r_ref]

    def evaluate(self, input_variables, parameter_values):
        input_values   = get_required_variable_values(self, input_variables)
        exposed_values = get_parameter_values(self, parameter_values)

        tot_phi = exposed_values["tot_phi"]
        kappas  = [exposed_values[f"kappa_{label}"] for label in self.ordered_names[:-1]]
        r       = self._ratio_mix(kappas)

        weights = [input_values[k] for k in self.weight_keys]
        if self.normalize:
            N_ref   = backend.sum(weights[-1])
            weights = [w / backend.sum(w) * N_ref for w in weights]

        safe_ref = backend.where(
            weights[-1] > 0,
            weights[-1],
            backend.zeros(weights[-1].shape) + 1.0
        )
        mixed = sum(r[i] * weights[i] for i in range(self.n_models))
        return backend.where(
            weights[-1] > 0,
            tot_phi * mixed / safe_ref,
            backend.zeros(mixed.shape)
        )


class BrokenPowerLawFlux(AbstractUnbinnedFactor):
    """
    Factor that applies a broken power law flux model.

    Parameters required by this factor are: `flux_norm`, `spectral_index_1`, `spectral_index_2` and `logEbreak`.
    Variables required by this factor are: `true_energy`.

    Args:
        name (str): Identifier for the factor.
        pivot_energy (float): Reference energy for the power law.
        baseline_norm (float): Baseline normalization factor.
        param_mapping (dict): Dictionary mapping factor parameter names to names in the parameter dictionary.
    """

    def __init__(
        self,
        name: str,
        pivot_energy: float,
        baseline_norm: float,
        param_mapping: dict[str, str] | None = None,
    ):
        super().__init__(name, param_mapping)

        self.pivot_energy = pivot_energy
        self.baseline_norm = baseline_norm

        self.factor_parameters: list[str] = ["flux_norm", "spectral_index_1", "spectral_index_2", "logEbreak"]
        self.req_vars: list[str] = ["true_energy"]

    @classmethod
    def construct_from(cls, config: dict[str, Any]) -> "BrokenPowerLawFlux":
        param_mapping = config.get("param_mapping", None)
        return BrokenPowerLawFlux(
            name=config["name"],
            pivot_energy=config["pivot_energy"],
            baseline_norm=config["baseline_norm"],
            param_mapping=param_mapping,
        )

    def evaluate(
        self,
        input_variables: dict[str, Array | float],
        parameter_values: dict[str, float],
    ) -> Array:
        input_values = get_required_variable_values(self, input_variables)
        exposed_values = get_parameter_values(self, parameter_values)
        true_energy = input_values["true_energy"]
        flux_norm = exposed_values["flux_norm"]
        spectral_index_1 = exposed_values["spectral_index_1"]
        spectral_index_2 = exposed_values["spectral_index_2"]
        Ebreak = 10**exposed_values["logEbreak"]

        flux = flux_norm

        #transform norm to  give flux at pivot energy
        flux *= backend.where(
            self.pivot_energy < Ebreak,
            (self.pivot_energy/Ebreak)**spectral_index_1,
            (self.pivot_energy/Ebreak)**spectral_index_2
                              )
        
        #calculate flux
        flux *= backend.where(
            true_energy < Ebreak,
            (true_energy/Ebreak)**(-spectral_index_1),
            (true_energy/Ebreak)**(-spectral_index_2),
        )

        return flux * self.baseline_norm

class GaisserZenithFactor(AbstractUnbinnedFactor):
    """
    Factor that applies the zenith-dependent piece of the Gaisser atmospheric
    neutrino flux parametrization, *excluding* the E^{-gamma} baseline shape.

    Intended to be multiplied with a separate spectral factor (e.g. a spline
    or `PowerLawFlux`) and a `FluxNorm` factor. This factor only contributes
    the pi/K bracket

        B(E, theta) = 1 / (1 + a * E * cos(theta*) / eps_pi)
                    + R_K * 1 / (1 + b * E * cos(theta*) / eps_K)

    normalized so that B(pivot_energy, vertical) = 1. Here `cos(theta*)` is
    the Chirkin (2004) Earth-curvature-corrected effective cosine (if
    `earth_curvature=True`), or plain `cos(theta)` otherwise. The formula
    is applied to the *atmospheric* zenith angle, which is symmetric in
    up/down, so the absolute value of `cos(true_zenith)` is used
    internally.

    Physical effect: the bracket is ~constant at low energies and adds an
    additional power of E that depends on `cos(theta*)` above the critical
    energies. Horizontal showers transition later, producing a relatively
    harder spectrum at the horizon (the "secant-theta" enhancement).

    Parameters required by this factor are: `kaon_pion_ratio`.
    Variables required by this factor are: `true_energy` and `true_zenith`
    (the zenith angle in radians).

    Args:
        name (str): Identifier for the factor.
        pivot_energy (float): Reference energy [GeV] at which the bracket is
            normalized to 1 (at vertical incidence). This factor evaluates
            to 1 at (pivot_energy, vertical).
        epsilon_pi (float): Pion critical energy [GeV]. Default 115 GeV.
        epsilon_K (float): Kaon critical energy [GeV]. Default 850 GeV.
        a_pi (float): Pion interaction coefficient inside the pion term.
            Default 1.0.
        b_K (float): Kaon interaction coefficient inside the kaon term.
            Default 1.0.
        earth_curvature (bool): If True, apply the Chirkin (2004) effective
            cosine to prevent the unphysical sec(theta) divergence at the
            horizon. Default True.
        param_mapping (dict): Dictionary mapping factor parameter names to
            names in the parameter dictionary.
    """

    # Chirkin (2004) parametrization constants for cos(theta*)
    _CHIRKIN_P1 = 0.102573
    _CHIRKIN_P2 = -0.068287
    _CHIRKIN_P3 = 0.958633
    _CHIRKIN_P4 = 0.0407253
    _CHIRKIN_P5 = 0.817285

    def __init__(
        self,
        name: str,
        pivot_energy: float,
        epsilon_pi: float = 115.0,
        epsilon_K: float = 850.0,
        a_pi: float = 1.0,
        b_K: float = 1.0,
        earth_curvature: bool = True,
        param_mapping: dict[str, str] | None = None,
    ):
        super().__init__(name, param_mapping)

        self.pivot_energy = pivot_energy
        self.epsilon_pi = epsilon_pi
        self.epsilon_K = epsilon_K
        self.a_pi = a_pi
        self.b_K = b_K
        self.earth_curvature = earth_curvature

        self.factor_parameters: list[str] = ["kaon_pion_ratio"]
        self.req_vars: list[str] = ["true_energy", "true_zenith"]

    @classmethod
    def construct_from(cls, config: dict[str, Any]) -> "GaisserZenithFactor":
        param_mapping = config.get("param_mapping", None)
        return GaisserZenithFactor(
            name=config["name"],
            pivot_energy=config["pivot_energy"],
            epsilon_pi=config.get("epsilon_pi", 115.0),
            epsilon_K=config.get("epsilon_K", 850.0),
            a_pi=config.get("a_pi", 1.0),
            b_K=config.get("b_K", 1.0),
            earth_curvature=config.get("earth_curvature", True),
            param_mapping=param_mapping,
        )

    def _chirkin_cos_theta_star(self, cos_theta: Any) -> Any:
        """
        Chirkin (2004) Earth-curvature corrected effective cosine.

        At vertical (cos_theta = 1) returns ~0.991; at horizon (cos_theta = 0)
        returns ~0.105, replacing the unphysical sec(theta) divergence of the
        flat-Earth approximation with a finite slant depth.
        """
        p1, p2, p3 = self._CHIRKIN_P1, self._CHIRKIN_P2, self._CHIRKIN_P3
        p4, p5 = self._CHIRKIN_P4, self._CHIRKIN_P5
        return backend.sqrt(
            cos_theta * cos_theta
            + p1 * p1
            + p2 * backend.power(cos_theta, p3)
            + p4 * backend.power(cos_theta, p5)
        )

    def _effective_cos_theta(self, cos_theta: Any) -> Any:
        if self.earth_curvature:
            return self._chirkin_cos_theta_star(cos_theta)
        return cos_theta

    def _bracket(
        self, energy: Any, cos_theta_star: Any, kaon_pion_ratio: Any
    ) -> Any:
        """Gaisser bracket [1/(1+a*E*cos*/eps_pi) + R*1/(1+b*E*cos*/eps_K)]."""
        pi_term = 1.0 / (
            1.0 + self.a_pi * energy * cos_theta_star / self.epsilon_pi
        )
        K_term = 1.0 / (
            1.0 + self.b_K * energy * cos_theta_star / self.epsilon_K
        )
        return pi_term + kaon_pion_ratio * K_term

    def evaluate(
        self,
        input_variables: dict[str, Array | float],
        parameter_values: dict[str, float],
    ) -> Array:
        input_values = get_required_variable_values(self, input_variables)
        exposed_values = get_parameter_values(self, parameter_values)

        true_energy = input_values["true_energy"]
        true_zenith = input_values["true_zenith"]
        kaon_pion_ratio = exposed_values["kaon_pion_ratio"]

        # Atmospheric flux is symmetric in up/down: use |cos(theta)| so the
        # parametrization (defined on downgoing) also applies to upgoing
        # events, which are produced in the opposite-hemisphere atmosphere.
        cos_theta = backend.abs(backend.cos(true_zenith))
        cos_theta_star = self._effective_cos_theta(cos_theta)

        # Per-event bracket
        bracket = self._bracket(true_energy, cos_theta_star, kaon_pion_ratio)

        # Normalize at (pivot_energy, vertical) using the same earth_curvature
        # setting, so the factor evaluates to 1 at the reference point
        # regardless of toggle.
        cos_theta_star_ref = self._effective_cos_theta(1.0)
        bracket_ref = self._bracket(
            self.pivot_energy, cos_theta_star_ref, kaon_pion_ratio
        )

        return bracket / bracket_ref


class FlavorRatio(AbstractUnbinnedFactor):
    """
    Factor that applies a power law flux model and scales each neutrino flavor

    Parameters required by this factor are: `flux_norm` and `spectral_index`.
    Variables required by this factor are: `true_energy`.

    Args:
        name (str): Identifier for the factor.
        pivot_energy (float): Reference energy for the power law.
        baseline_norm (float): Baseline normalization factor.
        param_mapping (dict): Dictionary mapping factor parameter names to names in the parameter dictionary.
    """

    def __init__(
        self,
        name: str,
        param_mapping: dict[str, str] | None = None,
    ):
        super().__init__(name, param_mapping)

        self.factor_parameters: list[str] = ["nue_ratio","nutau_ratio"]
        self.req_vars: list[str] = ["true_type"]

    @classmethod
    def construct_from(cls, config: dict[str, Any]) -> "FlavorRatio":
        param_mapping = config.get("param_mapping", None)
        return FlavorRatio(
            name=config["name"],
            param_mapping=param_mapping,
        )

    def evaluate(
        self,
        input_variables: dict[str, Array | float],
        parameter_values: dict[str, float],
    ) -> Array:
        input_values = get_required_variable_values(self, input_variables)
        exposed_values = get_parameter_values(self, parameter_values)
        true_type = input_values["true_type"]
        nue_ratio = exposed_values["nue_ratio"]
        nutau_ratio = exposed_values["nutau_ratio"]

        ratios = backend.zeros(true_type.shape)


        nue_mask = abs(true_type) == 12
        numu_mask = abs(true_type) == 14
        nutau_mask = abs(true_type) == 16

        ratios = backend.where(nue_mask,nue_ratio,ratios)
        ratios = backend.where(numu_mask,1.,ratios)
        ratios = backend.where(nutau_mask,nutau_ratio,ratios)

        
        return ratios

class FluxNorm(AbstractUnbinnedFactor):
    """
    Factor that applies a simple flux normalization.

    Parameters required by this factor are: `flux_norm`.
    
    Args:
        name (str): Identifier for the factor.
        param_mapping (dict): Dictionary mapping factor parameter names to names in the parameter dictionary.
    """

    def __init__(self, name: str, param_mapping: dict[str, str] | None = None):
        super().__init__(name, param_mapping)

        self.factor_parameters = ["flux_norm"]
        self.req_vars = []

    @classmethod
    def construct_from(cls, config: dict[str, Any]) -> "FluxNorm":
        param_mapping = config.get("param_mapping", None)
        return FluxNorm(
            name=config["name"],
            param_mapping=param_mapping,
        )

    def evaluate(
        self,
        input_variables: dict[str, Array | float],
        parameter_values: dict[str, float],
    ) -> Array:
        exposed_values = get_parameter_values(self, parameter_values)
        flux_norm = exposed_values["flux_norm"]

        return backend.array(flux_norm)



class SegmentedPlane(AbstractUnbinnedFactor):
    """
    Factor that applies a segment-wise delta gamma scaling and a flux norm to a precalculated Galactic Plane weight.

    Parameters required by this factor are: `segmented_norm_{i}` and `segmented_gamma_{i}` where i corresponds to each segment index.
    Variables required by this factor are: `true_energy`, `true_lat` and `true_lon`.

    Args:
        name (str): Identifier for the factor.
        reference_energy (float): Reference energy for scaling.
        baseline_flux (float): Overall scaling of the factor.
        segment_edges (list): List of all segment edges.
        height (float): Height cut around the galactic horizon.
        param_mapping (dict): Dictionary mapping factor parameter names to names in the parameter dictionary.
    """

    def __init__(
        self,
        name,
        param_mapping: dict[str, str] | None = None,
        reference_energy: float = 1e3,
        baseline_flux: float = 1.0,
        segment_edges: list = [0.],
        height: float = 3.14159265359,
    ):
        super().__init__(name, param_mapping)
        self.reference_energy = reference_energy
        self.baseline_flux = baseline_flux
        self.segment_edges = segment_edges
        self.num_segments = len(segment_edges)
        self.height = height

        self.factor_parameters = [f"galactic_norm_{i}" for i in range(self.num_segments)]
        self.factor_parameters += [f"galactic_gamma_{i}" for i in range(self.num_segments)]
        self.req_vars = ["true_energy", "true_lat", "true_lon"]

    @classmethod
    def construct_from(cls, config: dict[str, Any]) -> "SegmentedPlane":
        param_mapping = config.get("param_mapping", None)
        return SegmentedPlane(
            name=config["name"],
            reference_energy=config["reference_energy"],
            baseline_flux=config["baseline_flux"],
            segment_edges=config["segment_edges"],
            height=config["height"],
            param_mapping=param_mapping,
        )

    def evaluate(self, input_variables, parameter_values):
        input_values = get_required_variable_values(self, input_variables)
        exposed_values = get_parameter_values(self, parameter_values)

        norms = backend.asarray([exposed_values[f"galactic_norm_{i}"] for i in range(self.num_segments)])
        gammas = backend.asarray([exposed_values[f"galactic_gamma_{i}"] for i in range(self.num_segments)])

        true_energy = input_values["true_energy"]
        true_lat = input_values["true_lat"]
        true_lon = input_values["true_lon"]

        # Get segment number for each event
        edges = backend.sort(backend.asarray(self.segment_edges))
        segments = backend.searchsorted(edges, true_lon, side="right") - 1
        segments = backend.mod(segments, edges.shape[0]).astype(int)
        
        norm = norms[segments]
        gamma = gammas[segments]

        # check whether events are in plane or outside
        in_plane = backend.abs(true_lat) <= self.height

        weight = (
            norm
            * self.baseline_flux
            * backend.power(true_energy / self.reference_energy, -gamma)
        )

        weight = backend.where(in_plane, weight, 0.0)
        return weight



class GalacticPlaneBox(AbstractUnbinnedFactor):
    """
    Box-shaped analytical galactic-plane selector.

    Returns 1.0 for events inside the latitude band |true_lat| <= height
    (in radians) and 0.0 outside. Pure geometry — no fittable parameters
    and no longitude dependence (the box is a band in latitude only,
    spanning all longitudes).

    Intended to be multiplied with a spectral factor (e.g. `PowerLawFlux`
    or a spline) and a `FluxNorm` to model a galactic-plane flux
    component. Edges are hard; this introduces a non-differentiability in
    `true_lat` but `true_lat` is per-event input data, not a fit
    parameter, so gradient-based fits are unaffected.

    No parameters required by this factor.
    Variables required by this factor are: `true_lat` (in radians).

    Args:
        name (str): Identifier for the factor.
        height (float): Latitude half-width of the box in radians. Events
            with |true_lat| <= height return 1.0, others return 0.0.
        param_mapping (dict): Dictionary mapping factor parameter names
            to names in the parameter dictionary.
    """

    def __init__(
        self,
        name: str,
        height: float,
        param_mapping: dict[str, str] | None = None,
    ):
        super().__init__(name, param_mapping)
        self.height = height
        self.factor_parameters: list[str] = []
        self.req_vars: list[str] = ["true_lat"]

    @classmethod
    def construct_from(cls, config: dict[str, Any]) -> "GalacticPlaneBox":
        param_mapping = config.get("param_mapping", None)
        return GalacticPlaneBox(
            name=config["name"],
            height=config["height"],
            param_mapping=param_mapping,
        )

    def evaluate(
        self,
        input_variables: dict[str, Array | float],
        parameter_values: dict[str, float],
    ) -> Array:
        input_values = get_required_variable_values(self, input_variables)
        true_lat = input_values["true_lat"]
        in_plane = backend.abs(true_lat) <= self.height
        return backend.where(in_plane, 1.0, 0.0)


class SnowstormGauss(AbstractUnbinnedFactor):
    """
    Factor that implements a Gaussian reweighting scheme for systematic uncertainty modeling.

    Parameters required by this factor are: `scale`.
    Variables required by this factor are specified by `req_variable_name`.

    Args:
        name (str): Identifier for the factor.
        sys_gauss_width (float): Width of the Gaussian distribution.
        sys_sim_bounds (tuple): Bounds for the simulated parameter space (min, max).
        req_variable_name (str): Name of the required variable for reweighting.
        param_mapping (dict): Dictionary mapping factor parameter names to names in the parameter dictionary.
    """

    def __init__(
        self,
        name,
        sys_gauss_width,
        sys_sim_bounds,
        req_variable_name,
        param_mapping: dict[str, str] | None = None,
    ):
        super().__init__(name, param_mapping)

        self.sys_gauss_width = sys_gauss_width
        self.sys_sim_bounds = sys_sim_bounds
        self.req_vars = [req_variable_name]
        self.factor_parameters = ["scale"]

    @classmethod
    def construct_from(cls, config: dict[str, Any]) -> "SnowstormGauss":
        param_mapping = config.get("param_mapping", None)
        return SnowstormGauss(
            name=config["name"],
            sys_gauss_width=config["sys_gauss_width"],
            sys_sim_bounds=tuple(config["sys_sim_bounds"]),
            req_variable_name=config["req_variable_name"],
            param_mapping=param_mapping,
        )

    def evaluate(self, input_variables, parameter_values):
        input_values = get_required_variable_values(self, input_variables)
        exposed_values = get_parameter_values(self, parameter_values)
        sys_value = exposed_values["scale"]
        sys_par = input_values[self.req_vars[0]]

        return (
            backend.gauss_pdf(sys_par, sys_value, self.sys_gauss_width)
            / backend.gauss_cdf(self.sys_sim_bounds[1], sys_value, self.sys_gauss_width)
        ) / backend.uniform_pdf(sys_par, self.sys_sim_bounds[0], self.sys_sim_bounds[1])


class DeltaGamma(AbstractUnbinnedFactor):
    """
    Factor that applies a delta gamma scaling.

    Parameters required by this factor are: `delta_gamma`.
    Variables required by this factor are: `true_energy` and `median_energy`.

    Args:
        name (str): Identifier for the factor.
        reference_energy (float): Reference energy for scaling.
        param_mapping (dict): Dictionary mapping factor parameter names to names in the parameter dictionary.
    """

    def __init__(
        self,
        name,
        param_mapping: dict[str, str] | None = None,
        reference_energy: float = 1.0,
    ):
        super().__init__(name, param_mapping)
        self.reference_energy = reference_energy

        self.factor_parameters = ["delta_gamma"]
        self.req_vars = ["true_energy"]

    @classmethod
    def construct_from(cls, config: dict[str, Any]) -> "DeltaGamma":
        param_mapping = config.get("param_mapping", None)
        return DeltaGamma(
            name=config["name"],
            reference_energy=config["reference_energy"],
            param_mapping=param_mapping,
        )

    def evaluate(self, input_variables, parameter_values):
        input_values = get_required_variable_values(self, input_variables)
        exposed_values = get_parameter_values(self, parameter_values)

        delta_gamma = exposed_values["delta_gamma"]
        true_energy = input_values["true_energy"]
        # median_energy = input_values["median_energy"]
        return backend.power(true_energy / self.reference_energy, -delta_gamma)


class ModelInterpolator(AbstractUnbinnedFactor):
    """
    Interpolation between two models.

    Parameters required by this factor are: `lambda_int`.
    Variables required by this factor are: `baseline_weight` and `alternative_weight`.

    Args:
        name (str): Identifier for the factor.
        baseline_weight (str): Name of the baseline weight variable.
        alternative_weight (str): Name of the alternative weight variable.
        param_mapping (dict): Dictionary mapping factor parameter names to names in the parameter dictionary.
    """

    def __init__(
        self,
        name: str,
        baseline_weight: str,
        alternative_weight: str,
        param_mapping: dict[str, str] | None = None,
    ):
        super().__init__(name, param_mapping)
        self.base_key = baseline_weight
        self.alt_key = alternative_weight
        self.req_vars = [self.base_key, self.alt_key]
        self.factor_parameters: list[str] = ["lambda_int"]

    @classmethod
    def construct_from(cls, config: dict[str, Any]) -> "ModelInterpolator":
        param_mapping = config.get("param_mapping", None)
        return ModelInterpolator(
            name=config["name"],
            baseline_weight=config["baseline_weight"],
            alternative_weight=config["alternative_weight"],
            param_mapping=param_mapping,
        )

    def evaluate(
        self,
        input_variables: dict[str, float | Array],
        parameter_values: dict[str, float],
    ) -> Array:
        input_values = get_required_variable_values(self, input_variables)
        exposed_values = get_parameter_values(self, parameter_values)
        baseline_weight = input_values[self.base_key]
        alternative_weight = input_values[self.alt_key]
        lambda_int = exposed_values["lambda_int"]

        # If baseline weight is 0 also return 1
        sanitized_baseline_weight = backend.where(
            baseline_weight == 0, 1, baseline_weight
        )

        log_sanitized_baseline_weight = backend.log(sanitized_baseline_weight)
        log_alternative_weight = backend.log(alternative_weight)

        result = backend.where(
            baseline_weight == 0,
            1,
            (1 - lambda_int)
            + lambda_int
            * backend.exp(log_alternative_weight - log_sanitized_baseline_weight),
        )

        return result

class GradientReweight(AbstractUnbinnedFactor):
    """
    Gradient reweight application. (e.g barr parameters)
    Requires precalculated gradients.

    Parameters required by this factor are the keys of `gradient_key_mapping`.
    Variables required by this factor are the values of `gradient_key_mapping` and `baseline_weight`.

    Args:
        name (str): Identifier for the factor.
        gradient_key_mapping (dict): Dictionary mapping exposed variable names to gradient variable names.
        baseline_weight (str): Name of the baseline weight variable.
        base_value_dict (dict, optional): Base value per parameter (default 0).
        param_mapping (dict, optional): Mapping of parameter names.
    """

    def __init__(
        self,
        name: str,
        gradient_key_mapping: dict[str, str],
        baseline_weight: str,
        base_value_dict: dict[str, float] | None = None,
        param_mapping: dict[str, str] | None = None,
    ) -> None:
        super().__init__(name, param_mapping)
        self.baseline_weight = baseline_weight
        self.grad_key_map = gradient_key_mapping
        self.req_vars = [*self.grad_key_map.values(), self.baseline_weight]
        self.factor_parameters = list(self.grad_key_map.keys())
        self.base_value_dict = base_value_dict if base_value_dict is not None else {}

        self._eps = 1e-36

    @classmethod
    def construct_from(cls, config: dict[str, Any]) -> "GradientReweight":
        return cls(
            name=config["name"],
            gradient_key_mapping=config["gradient_key_mapping"],
            baseline_weight=config["baseline_weight"],
            base_value_dict=config.get("base_values"),
            param_mapping=config.get("param_mapping"),
        )

    def evaluate(
        self,
        input_variables: dict[str, float | Array],
        parameter_values: dict[str, float],
    ) -> Array:
        input_values = get_required_variable_values(self, input_variables)
        exposed_values = get_parameter_values(self, parameter_values)
        baseline = input_values.get(self.baseline_weight, 1.0)
        reweight = backend.array(baseline)
        for par in self.factor_parameters:
            par_gradient = input_variables[self.grad_key_map[par]]
            par_value = exposed_values[par]
            base_value = self.base_value_dict.get(par, 0.0)
            reweight += (base_value - par_value) * par_gradient

        safe_baseline = backend.where(baseline > self._eps, baseline, backend.zeros(baseline.shape) + 1)
        result = reweight / safe_baseline
        return backend.where(baseline > self._eps, result, backend.zeros(result.shape))



class ClassifierGradientReweight(AbstractUnbinnedFactor):
    """
    Per-event reweighting using classifier-fitted polynomial coefficients
    in log-weight space. Implements:

        r_j(alpha) = exp( sum_{param,p} g_{param,p,j} * (alpha_param - alpha_nom_param)^p )

    The g columns are expected to be present in the dataset, written by gradients.py
    with the naming convention g_{param}_{order} (e.g. g_abs_1, g_qeff_2).

    Parameters required by this factor are the unique parameter names in `poly_features`.
    Variables required by this factor are the g columns derived from `poly_features`.

    Args:
        name (str): Identifier for the factor.
        poly_features (list): List of (param, order) tuples matching those used in training,
                              e.g. [("abs", 1), ("abs", 2), ("qeff", 1), ("qeff", 2)].
        nominal_values (dict): Nominal systematic values, e.g. {"abs": 1.0, "qeff": 1.0}.
        gradient_col_template (str): Format string for gradient column names.
                                     Defaults to "g_{param}_{order}".
        param_mapping (dict, optional): Parameter name remapping passed to base class.
    """

    def __init__(
        self,
        name: str,
        poly_features: list[tuple[str, int]],
        nominal_values: dict[str, float],
        gradient_col_template: str = "g_{param}_{order}",
        param_mapping: dict[str, str] | None = None,
    ):
        super().__init__(name, param_mapping)
        self.poly_features          = poly_features
        self.nominal_values         = nominal_values
        self.gradient_col_template  = gradient_col_template

        # One input variable per polynomial term (the g columns in the dataset)
        self.req_vars = [
            gradient_col_template.format(param=param, order=order)
            for param, order in poly_features
        ]
        # One free parameter per unique systematic (duplicates collapsed)
        self.factor_parameters = list(dict.fromkeys(param for param, _ in poly_features))

    @classmethod
    def construct_from(cls, config: dict[str, Any]) -> "ClassifierGradientReweight":
        return cls(
            name                   = config["name"],
            poly_features          = [tuple(pf) for pf in config["poly_features"]],
            nominal_values         = config["nominal_values"],
            gradient_col_template  = config.get("gradient_col_template", "g_{param}_{order}"),
            param_mapping          = config.get("param_mapping", None),
        )

    def evaluate(
        self,
        input_variables: dict[str, float | Array],
        parameter_values: dict[str, float],
    ) -> Array:
        input_values   = get_required_variable_values(self, input_variables)
        exposed_values = get_parameter_values(self, parameter_values)

        log_r = backend.zeros(
            input_values[self.req_vars[0]].shape
        )
        for param, order in self.poly_features:
            col         = self.gradient_col_template.format(param=param, order=order)
            g_col       = input_values[col]
            delta_alpha = exposed_values[param] - self.nominal_values[param]
            log_r       = log_r + (delta_alpha ** order) * g_col

        return backend.exp(log_r)

class VetoThreshold(AbstractUnbinnedFactor):
    """
    Changes the atm. passing fraction according to a second-order expansion of
    log10(splined_passing_fraction)

    Parameters required by this factor are: `e_threshold`.
    Variables required by this factor are the coefficients of the expansion.
    """

    def __init__(
        self,
        name,
        threshold_a,
        threshold_b,
        threshold_c,
        rescale_energy,
        anchor_energy,
        param_mapping: dict[str, str] | None = None,
    ):
        """
        Read fir coefficients as well as anchor energy [GeV]

        Args:
            threshold_: coefficients of second-order expansion
            anchor_energy: energy at which log10(PF) was expanded
            rescale_energy: scale 10**(fit parameter) to energy # TODO
        """

        super().__init__(name, param_mapping)

        self.a = threshold_a
        self.b = threshold_b
        self.c = threshold_c
        self.e_rescale = rescale_energy
        self.e_anchor = anchor_energy
        self.req_vars = [self.a, self.b, self.c]
        self.factor_parameters: list[str] = ["e_threshold"]

    @classmethod
    def construct_from(cls, config: dict[str, Any]) -> "VetoThreshold":
        param_mapping = config.get("param_mapping", None)
        return VetoThreshold(
            name=config["name"],
            threshold_a=config["threshold_a"],
            threshold_b=config["threshold_b"],
            threshold_c=config["threshold_c"],
            rescale_energy=config["rescale_energy"],
            anchor_energy=config["anchor_energy"],
            param_mapping=param_mapping,
        )

    def evaluate(
        self,
        input_variables: dict[str, float | Array],
        parameter_values: dict[str, float],
    ) -> Array:
        input_values = get_required_variable_values(self, input_variables)
        exposed_values = get_parameter_values(self, parameter_values)
        e_threshold = exposed_values["e_threshold"]
        a = input_values[self.a]
        b = input_values[self.b]
        c = input_values[self.c]
        # parameter value to original energy scale, minus point at which
        # expansion was done
        # parameter itself transformed to log10:
        # e_t is log_10(energy threshold / 100 GeV)
        e = self.e_rescale * backend.exp(backend.log(10) * e_threshold) - self.e_anchor
        # i.e. energy threshold in [5 GeV, 3 TeV] = e_t in [-1.301, 1.477]

        # second order expansion from fit coefficients
        log_pf = a + b * e + c * e * e
        # expansion is in log10(passing_fraction)
        reweight = backend.exp(backend.log(10) * log_pf)
        # atm. weights are multiplied by passing fraction
        return reweight

class FixedVeto(AbstractUnbinnedFactor):
    """
    Applies a fixed per-event passing fraction to the component weights.

    No parameters required.
    Variables required are the per-event passing fractions.
    
    Args:
        name (str): Identifier for the factor.
        param_mapping (dict): Dictionary mapping factor parameter names to names in the parameter dictionary.
    """

    def __init__(self, 
                 name: str, 
                 passing_fraction: str,
                 param_mapping: dict[str, str] | None = None):
        super().__init__(name, param_mapping)

        self.factor_parameters = []
        self.pf_key = passing_fraction
        self.req_vars = [self.pf_key]


    @classmethod
    def construct_from(cls, config: dict[str, Any]) -> "FixedVeto":
        param_mapping = config.get("param_mapping", None)
        return FixedVeto(
            name=config["name"],
            passing_fraction=config["passing_fraction"],
            param_mapping=param_mapping,
        )

    def evaluate(
        self,
        input_variables: dict[str, Array | float],
        parameter_values: dict[str, float],
    ) -> Array:
        
        input_values = get_required_variable_values(self, input_variables)
        pf = input_values[self.pf_key]

        return backend.array(pf)

class SoftCut(AbstractUnbinnedFactor):
    """
    Factor for a soft cut on a specific variable.

    Parameters required by this factor are: `soft_cut`.
    Variables required by this factor are specified by `cut_variable`.
    
    Args:
        name (str): Identifier for the factor.
        cut_variable (str): Name of the variable to apply the soft cut on.
        slope (float): Slope of the sigmoid function defining the softness of the cut.
        param_mapping (dict): Dictionary mapping factor parameter names to names in the parameter dictionary.

    """

    def __init__(
        self,
        name: str,
        cut_variable: str,
        slope: float,
        cut_value: float,
        param_mapping: dict[str, str] | None = None,
    ):
        super().__init__(name, param_mapping)

        self.cut_variable = cut_variable
        self.slope = slope
        self.cut_value = cut_value
        self.factor_parameters = []#["soft_cut"]
        self.req_vars = [self.cut_variable]

    @classmethod
    def construct_from(cls, config: dict[str, Any]) -> "SoftCut":
        param_mapping = config.get("param_mapping", None)
        return SoftCut(
            name=config["name"],
            cut_variable=config["cut_variable"],
            slope=config["slope"],
            cut_value=config["cut_value"],
            param_mapping=param_mapping,
        )

    def evaluate(
        self,
        input_variables: dict[str, float | Array],
        parameter_values: dict[str, float],
    ) -> Array:
        input_values = get_required_variable_values(self, input_variables)
        #exposed_values = get_parameter_values(self, parameter_values)

        cut_var = backend.asarray(input_values[self.cut_variable])
        cut_val = self.cut_value#exposed_values["soft_cut"]

        return backend.sigmoid(self.slope * (cut_var - cut_val))


class PerBinPolynomial(AbstractBinnedFactor):
    """
    Factor that applies a polynomial reweighting per bin.
    The polynomial coefficients are provided as a list of lists,
    where each inner list corresponds to a bin and contains the coefficients
    for the polynomial in that bin.

    Parameters required by this factor are: `scale`.

    Args:
        name (str): Identifier for the factor.
        binning (AbstractBinning): Binning object for the factor.
        coefficients (List[List[float]]): List of lists containing polynomial coefficients for each bin.
        param_mapping (Optional[Dict[str, str]]): Dictionary mapping factor parameter names to names in the parameter dictionary.
    """

    def __init__(
        self,
        name: str,
        binning: AbstractBinning,
        coefficients: Array,
        param_mapping: dict[str, str] | None = None,
    ):
        super().__init__(name, binning, param_mapping)

        if coefficients.shape[0] not in [2, 3]:
            raise ValueError(
                "PerBinPolynomial only supports up to 2nd and 3rd order polynomials."
            )

        if self.binning.hist_dims != coefficients.shape[1:]:
            raise ValueError(
                f"Shape of coefficients {coefficients.shape[1:]} does not match binning dimensions {self.binning.hist_dims}."
            )

        self.coefficients = coefficients
        self.factor_parameters = ["scale"]

    @classmethod
    def construct_from(
        cls, config: dict[str, Any], binning: AbstractBinning
    ) -> "PerBinPolynomial":
        
        coeffs_file = config.get("coefficients_file", None)
        if coeffs_file is not None:
            with open(coeffs_file, "rb") as f:
                coefficients = pickle.load(f)
        else:
            raise ValueError(
                "Configuration must contain 'coefficients_file' key to load polynomial coefficients."
            )
        
        return PerBinPolynomial(
            name=config["name"],
            binning=binning,
            coefficients=coefficients,
            param_mapping=config.get("param_mapping", None),
        )

    def evaluate(
        self, input_variables, parameter_values: dict[str, float]
    ) -> tuple[Array, Array | None]:
        """
        Evaluate the polynomial reweighting for each bin based on the input variables.

        Args:
            input_variables (dict): Dictionary containing input variables.
            parameter_values (dict): Dictionary containing parameter values.

        Returns:
            Tuple[Array, Array]: Mean and variance of the polynomial reweighting per bin.
        """
        
        exposed_values = get_parameter_values(self, parameter_values)
        scale = exposed_values["scale"]


        if self.coefficients.shape[0] == 2:
            mu_add = scale * self.coefficients[0] + self.coefficients[1]

        elif self.coefficients.shape[0] == 3:
            mu_add = (
                scale**2 * self.coefficients[0]
                + scale * self.coefficients[1] 
                + self.coefficients[2]
            )
        else:
            raise RuntimeError(
                "PerBinPolynomial only supports 2nd and 3rd order polynomials")
        
        return mu_add, None

class SnowStormGradient(AbstractBinnedFactor):
    """
    Factor that applies a systematic parameter gradient.
    Is applied additive to each detector histogram.
    """

    def __init__(
        self,
        name: str,
        binning: AbstractBinning,
        parameters: list[str],
        gradient_names: list[str],
        default: list[float],
        split_values: list[float],
        gradient_pickle: str,
        param_mapping: dict[str, str] | None = None,
    ):
        """
        Parameters
        ----------
        name : str
            Name of the factor
        binning : AbstractBinning
            Binning object for the factor
        parameters : list
            List of parameter names
        gradient_names : list
            List of gradient dictionary keys for each parameter
        default : list
            List of default parameter values
        split_values : list
            List of split values for each parameter
        gradient_pickle : str
            Path to pickle file containing the gradients

        """
        super().__init__(name, binning, param_mapping)

        self.defaults = default
        self.split_values = split_values
        self.gradient_names = gradient_names

        with open(gradient_pickle, "rb") as f:
            self.gradients = pickle.load(f)

        self.factor_parameters = parameters

        ndim_grads = [len(be) - 1 for be in self.gradients["binning"]]

        for gname in self.gradient_names:
            grad = self.gradients[gname]["gradient"]
            if grad.shape != tuple(ndim_grads):
                raise ValueError(
                   f"Gradient '{gname}' has shape {grad.shape}, expected {ndim_grads}"
                )

        if list(self.binning.hist_dims) != ndim_grads:
            raise ValueError(
                f"Mismatch between binning dimensions ({self.binning.hist_dims}) and gradient dimensions ({ndim_grads})"
            )

        # TODO: check if bin edges are compatible?

    @classmethod
    def construct_from(
        cls, config: dict[str, Any], binning: AbstractBinning
    ) -> "SnowStormGradient":
        return SnowStormGradient(
            name=config["name"],
            binning=binning,
            parameters=config["parameters"],
            gradient_names=config["gradient_names"],
            default=config["default"],
            split_values=config["split_values"],
            gradient_pickle=config["gradient_pickle"],
            param_mapping=config.get("param_mapping", None),
        )

    def evaluate(
        self, input_variables, parameter_values: dict[str, float]
    ) -> tuple[Array, Array]:
        """
        Evaluate the systematic parameter gradient for the given
        detector configuration and the given exposed variables.

        """

        t_gradients = float(self.gradients["livetime"])
        exposed_values = get_parameter_values(self, parameter_values)

        # calculate variation of systematic parameters w.r.t. split
        #   value in order to correctly relate to the gradient dict.
        #   Overall parameter shifts are taken into account here so
        #   that gradients are applied w.r.t. their split value
        #   but the fit parameter itself corresponds to the shifted value
        mu_add = backend.zeros(self.binning.hist_dims)
        ssq_add = backend.zeros(self.binning.hist_dims)

        for i, sys_par in enumerate(self.exposed_parameters):
            sys_val = exposed_values[sys_par]
            gradient: Array = self.gradients[self.gradient_names[i]]

            mu_add += (sys_val - self.split_values[i]) * gradient["gradient"]
            ssq_add += (
                (sys_val - self.split_values[i]) * gradient["gradient_error"]
            ) ** 2

        return mu_add / t_gradients, ssq_add / t_gradients**2


class ScaledTemplate(AbstractBinnedFactor):
    def __init__(
        self,
        name: str,
        binning: AbstractBinning,
        template_file: str,
        param_mapping: dict[str, str] | None = None,
    ):
        super().__init__(name, binning, param_mapping)

        with open(template_file, "rb") as f:
            self.template = pickle.load(f)

        self.factor_parameters = ["template_norm"]

    @classmethod
    def construct_from(
        cls, config: dict[str, Any], binning: AbstractBinning
    ) -> "ScaledTemplate":
        return ScaledTemplate(
            name=config["name"],
            binning=binning,
            template_file=config["template_file"],
            param_mapping=config.get("param_mapping", None),
        )

    def evaluate(
        self, input_variables, parameter_values: dict[str, float]
    ) -> tuple[Array, Array | None]:
        exposed_values = get_parameter_values(self, parameter_values)
        template_norm = exposed_values["template_norm"]

        # TODO: compare template binning with configured one
        if "template_fluctuation" in self.template:
            template_fluct = (
                self.template["template_fluctuation"] * template_norm
            ) ** 2
            template_fluct = template_fluct.reshape(self.binning.hist_dims)
        else:
            template_fluct = None
        return (self.template["template"] * template_norm).reshape(
            self.binning.hist_dims
        ), template_fluct


class BinnedSignalMixture(AbstractBinnedFactor):
    """
    Binned signal mixture factor using pre-computed per-model histograms.

    Implements the same ratio parametrisation as ``SignalMixture`` but operates
    on pre-histogrammed templates loaded from a pickle file rather than
    per-event weights.

    The pickle file must be a dict mapping model name → histogram array.  Each
    array is reshaped to ``binning.hist_dims`` internally.

    Parameters: ``tot_phi``, and ``kappa_{label}`` for every non-reference model.

    Args:
        name (str): Identifier for the factor.
        binning (AbstractBinning): Binning for the factor.
        template_files (Dict[str, str]): Mapping of model name to pickle file path.
            Each file must follow the ``ScaledTemplate`` format:
            ``{"template": array}`` with an optional ``"template_fluctuation"`` key.
        reference_model (str): Name of the reference model.
        normalize (bool): If True, rescale each template so its sum equals the
            reference template sum before mixing.  Default True.
        param_mapping (dict, optional): Parameter name remapping.
    """

    def __init__(
        self,
        name: str,
        binning: AbstractBinning,
        template_files: dict[str, str],
        reference_model: str,
        normalize: bool = True,
        param_mapping: dict[str, str] | None = None,
    ):
        super().__init__(name, binning, param_mapping)

        model_names = list(template_files.keys())
        assert len(model_names) >= 2, "BinnedSignalMixture requires at least 2 models."
        assert reference_model in model_names, (
            f"reference_model '{reference_model}' not in template_files."
        )

        self.templates = {}
        for model_name, path in template_files.items():
            with open(path, "rb") as f:
                self.templates[model_name] = pickle.load(f)

        self.model_names = model_names
        self.reference_model = reference_model
        self.normalize = normalize

        # Non-reference models first, reference last — same ordering as SignalMixture.
        self.ordered_names = [n for n in model_names if n != reference_model] + [reference_model]

        self.factor_parameters = ["tot_phi"] + [
            f"kappa_{label}" for label in self.ordered_names[:-1]
        ]

    @classmethod
    def construct_from(
        cls, config: dict[str, Any], binning: AbstractBinning
    ) -> "BinnedSignalMixture":
        return cls(
            name=config["name"],
            binning=binning,
            template_files=config["template_files"],
            reference_model=config["reference_model"],
            normalize=config.get("normalize", True),
            param_mapping=config.get("param_mapping", None),
        )

    def _ratio_mix(self, kappas: list[Any]) -> list[Any]:
        """Ratio parametrisation: kappa_i = N_i / N_ref, fractions sum to 1."""
        denom = sum(kappas) + backend.array(1.0)
        return [k / denom for k in kappas] + [backend.array(1.0) / denom]

    def evaluate(
        self, input_variables, parameter_values: dict[str, float]
    ) -> tuple[Array, Array | None]:
        exposed_values = get_parameter_values(self, parameter_values)

        tot_phi = exposed_values["tot_phi"]
        kappas = [exposed_values[f"kappa_{label}"] for label in self.ordered_names[:-1]]
        r = self._ratio_mix(kappas)

        hists = [
            backend.asarray(self.templates[name]["template"]).reshape(self.binning.hist_dims)
            for name in self.ordered_names
        ]

        flucts = [
            backend.asarray(self.templates[name]["template_fluctuation"]).reshape(self.binning.hist_dims)
            if "template_fluctuation" in self.templates[name] else None
            for name in self.ordered_names
        ]

        if self.normalize:
            ref_sum = backend.sum(hists[-1])
            scale_factors = []
            for h in hists:
                h_sum = backend.sum(h)
                safe_sum = backend.where(h_sum > 0, h_sum, backend.zeros(h_sum.shape)+1.0)
                scale_factors.append(backend.where(h_sum > 0, ref_sum / safe_sum, backend.zeros(h_sum.shape)+1.0))
            hists  = [h * s for h, s in zip(hists, scale_factors)]
            flucts = [f * s if f is not None else None for f, s in zip(flucts, scale_factors)]

        mixed = sum(r[i] * hists[i] for i in range(len(self.ordered_names)))

        if all(f is not None for f in flucts):
            mixed_fluct = sum(
                (r[i] * tot_phi * flucts[i]) ** 2
                for i in range(len(self.ordered_names))
            )
        else:
            mixed_fluct = None

        return tot_phi * mixed, mixed_fluct

class FlowStormSurrogate(AbstractUnbinnedFactor):
    """
    Per-event detector-systematics weight from a FlowStorm surrogate fit
    (fit_weight_surrogate.py), for any surrogate type:

        weight = exp(log w(d)),   d = parameter - nominal   (physical units)

        linear      log w = sum_i b_i d_i                        columns b__<sys>
        quadratic   ... + sum_{i<=j} c_ij d_i d_j                 columns c__<sys>__<sys>
        spline      log w = sum_i spline_i(d_i)                   columns s__<sys>__k<k>
                    (natural cubic spline through log w at the knots, linear beyond them)

    Terms, nominal values and knots come from the surrogate's surrogate_meta.json.
    The per-event coefficients are dataset columns with the same names as in the
    coefficient file (add them with add_coefs_to_pyff_dataset.py, and list each
    one in the dataset's param_mapping). The factor's parameters are the
    surrogate's systematics (ice_abs, dom_eff, ...); rename them with
    param_mapping as usual.

    Config:
      - name: "detector_sys"
        type: "FlowStormSurrogate"
        meta_path: "/path/to/weight_surrogate_spline_f1/surrogate_meta.json"
    """

    def __init__(self, name: str, meta_path: str, param_mapping: dict[str, str] | None = None):
        import json

        super().__init__(name, param_mapping)
        with open(meta_path) as f:
            meta = json.load(f)
        self.systematics = list(meta["sys_params"])
        self.nominal = dict(zip(self.systematics, meta["nominal"]))

        # one entry per surrogate term: (kind, column, systematic(s) / spline piece)
        self.terms = []
        for term, column in zip(meta["terms"], meta["columns"]):
            if term[0] == "s":                                   # ["s", j, k, knots]
                _, j, k, knots = term
                self.terms.append(("spline", column, self.systematics[j], self._spline_piece(knots, k)))
            elif len(term) == 1:                                 # [i]
                self.terms.append(("linear", column, self.systematics[term[0]]))
            else:                                                # [i, j]
                self.terms.append(("product", column, self.systematics[term[0]], self.systematics[term[1]]))

        self.req_vars = list(meta["columns"])
        self.factor_parameters = self.systematics

    @classmethod
    def construct_from(cls, config: dict[str, Any]) -> "FlowStormSurrogate":
        return cls(
            name=config["name"],
            meta_path=config["meta_path"],
            param_mapping=config.get("param_mapping", None),
        )

    @staticmethod
    def _spline_piece(knots, k):
        """The natural cubic spline that is 1 at knot k and 0 at all other knots, as
        piecewise cubic coefficients, plus its value and slope at both ends (for the
        linear continuation beyond the outer knots)."""
        import numpy as np
        from scipy.interpolate import CubicSpline

        x = np.asarray(knots, dtype=float)
        spline = CubicSpline(x, np.eye(len(x))[k], bc_type="natural")
        slope = spline.derivative()
        return {"knots": x, "coef": spline.c,
                "left": (float(spline(x[0])), float(slope(x[0]))),
                "right": (float(spline(x[-1])), float(slope(x[-1])))}

    @staticmethod
    def _spline_value(piece, d):
        """Value of that spline at d. Only arithmetic and comparisons: works for a
        traced parameter, so the factor stays differentiable."""
        x, c = piece["knots"], piece["coef"]
        value = 0.0
        for m in range(len(x) - 1):
            t = d - x[m]
            cubic = ((c[0, m] * t + c[1, m]) * t + c[2, m]) * t + c[3, m]
            is_last = m == len(x) - 2
            inside = (d >= x[m]) * ((d <= x[m + 1]) if is_last else (d < x[m + 1]))
            value = value + inside * cubic
        (v0, s0), (v1, s1) = piece["left"], piece["right"]
        value = value + (d < x[0]) * (v0 + s0 * (d - x[0]))
        value = value + (d > x[-1]) * (v1 + s1 * (d - x[-1]))
        return value

    def evaluate(
        self,
        input_variables: dict[str, float | Array],
        parameter_values: dict[str, float],
    ) -> Array:
        columns = get_required_variable_values(self, input_variables)
        params = get_parameter_values(self, parameter_values)
        d = {s: params[s] - self.nominal[s] for s in self.systematics}

        log_w = backend.zeros(columns[self.req_vars[0]].shape)
        for term in self.terms:
            kind, column = term[0], term[1]
            if kind == "linear":
                factor = d[term[2]]
            elif kind == "product":
                factor = d[term[2]] * d[term[3]]
            else:
                factor = self._spline_value(term[3], d[term[2]])
            log_w = log_w + factor * columns[column]
        return backend.exp(log_w)

class ProjectedGalacticDisk(AbstractUnbinnedFactor):
    """
    Sky profile of an axisymmetric Galactic disk population as seen from the Sun.

    Projects n(R, z) ∝ (R/r_sun)^alpha * exp(-beta (R - r_sun)/r_sun) * exp(-|z|/h) along the
    line of sight, normalized to unit integral over the sky [sr^-1]. The map is computed once
    at construction and interpolated per event. Intended to be multiplied with a spectral
    factor (e.g. `PowerLawFlux`).

    No parameters required by this factor.
    Variables required by this factor are: `true_lat` and `true_lon` (radians).

    Args:
        name (str): Identifier for the factor.
        radial_profile (str): "green2015", "case_bhattacharya", "lorimer2006" or "custom".
        alpha (float): Radial power-law index (required for "custom").
        beta (float): Radial exponential index (required for "custom").
        scale_height (float): Exponential scale height in kpc.
        r_sun (float): Galactocentric radius of the Sun in kpc.
        r_max (float): Outer edge of the disk in kpc.
        min_distance (float): Ignore sources closer than this distance in kpc.
        param_mapping (dict): Dictionary mapping factor parameter names to names in the parameter dictionary.
    """

    RADIAL_PROFILES = {
        "green2015": (1.09, 3.87),
        "case_bhattacharya": (2.0, 3.53),
        "lorimer2006": (1.9, 5.0),
    }
    PI = 3.141592653589793
    N_LON = 361
    N_LAT = 400
    N_LOS = 300

    def __init__(
        self,
        name: str,
        radial_profile: str = "green2015",
        alpha: float | None = None,
        beta: float | None = None,
        scale_height: float = 0.1,
        r_sun: float = 8.5,
        r_max: float = 20.0,
        min_distance: float = 0.0,
        param_mapping: dict[str, str] | None = None,
    ):
        super().__init__(name, param_mapping)

        if radial_profile == "custom":
            if alpha is None or beta is None:
                raise ValueError("radial_profile 'custom' requires alpha and beta.")
        elif radial_profile not in self.RADIAL_PROFILES:
            raise ValueError(f"Unknown radial_profile '{radial_profile}'.")
        preset = self.RADIAL_PROFILES.get(radial_profile, (None, None))
        self.alpha = preset[0] if alpha is None else alpha
        self.beta = preset[1] if beta is None else beta
        self.scale_height = scale_height
        self.r_sun = r_sun
        self.r_max = r_max
        self.min_distance = min_distance

        self.factor_parameters: list[str] = []
        self.req_vars: list[str] = ["true_lat", "true_lon"]

        self.lon_grid, self.lat_grid, self.sky_map = self._compute_sky_map()

    @classmethod
    def construct_from(cls, config: dict[str, Any]) -> "ProjectedGalacticDisk":
        param_mapping = config.get("param_mapping", None)
        return ProjectedGalacticDisk(
            name=config["name"],
            radial_profile=config.get("radial_profile", "green2015"),
            alpha=config.get("alpha", None),
            beta=config.get("beta", None),
            scale_height=config.get("scale_height", 0.1),
            r_sun=config.get("r_sun", 8.5),
            r_max=config.get("r_max", 20.0),
            min_distance=config.get("min_distance", 0.0),
            param_mapping=param_mapping,
        )

    def _compute_sky_map(self):
        def trapezoid(y, x):
            return backend.sum(0.5 * (y[..., 1:] + y[..., :-1]) * backend.diff(x), axis=-1)

        lon = backend.linspace(0.0, self.PI, self.N_LON)
        t = 7.0 * backend.linspace(0.0, 1.0, self.N_LAT)
        lat = 0.5 * self.PI * (backend.exp(t) - backend.exp(-t)) / (backend.exp(7.0) - backend.exp(-7.0))
        u = (backend.exp(6.0 * backend.linspace(0.0, 1.0, self.N_LOS)) - 1.0) / (backend.exp(6.0) - 1.0)
        s = self.min_distance + (self.r_sun + self.r_max - self.min_distance) * u

        q = backend.reshape(backend.cos(lat), (1, -1, 1)) * backend.reshape(s, (1, 1, -1))
        z = backend.abs(backend.reshape(backend.sin(lat), (1, -1, 1)) * backend.reshape(s, (1, 1, -1)))

        @backend.compile
        def los_integral(l):
            R2 = (self.r_sun - q * backend.cos(l)) ** 2 + (q * backend.sin(l)) ** 2
            log_density = (
                0.5 * self.alpha * backend.log(R2 / self.r_sun**2)
                - self.beta * (backend.sqrt(R2) - self.r_sun) / self.r_sun
                - z / self.scale_height
            )
            return trapezoid(backend.where(R2 <= self.r_max**2, backend.exp(log_density), 0.0), s)

        chunks = [los_integral(backend.reshape(lon[k : k + 19], (-1, 1, 1))) for k in range(0, self.N_LON, 19)]
        sky_map = backend.reshape(backend.asarray(chunks), (self.N_LON, self.N_LAT))

        # the grid covers one quadrant of the symmetric profile
        norm = 4.0 * trapezoid(trapezoid(sky_map * backend.cos(lat), lat), lon)
        return lon, lat, sky_map / norm

    def evaluate(
        self,
        input_variables: dict[str, Array | float],
        parameter_values: dict[str, float],
    ) -> Array:
        input_values = get_required_variable_values(self, input_variables)
        abs_lon = backend.abs(backend.mod(input_values["true_lon"] + self.PI, 2.0 * self.PI) - self.PI)
        abs_lat = backend.clip(backend.abs(input_values["true_lat"]), 0.0, 0.5 * self.PI)

        i = backend.clip(backend.searchsorted(self.lon_grid, abs_lon) - 1, 0, self.N_LON - 2)
        j = backend.clip(backend.searchsorted(self.lat_grid, abs_lat) - 1, 0, self.N_LAT - 2)
        tx = (abs_lon - self.lon_grid[i]) / (self.lon_grid[i + 1] - self.lon_grid[i])
        ty = (abs_lat - self.lat_grid[j]) / (self.lat_grid[j + 1] - self.lat_grid[j])

        m = self.sky_map
        return (
            (1.0 - tx) * (1.0 - ty) * m[i, j]
            + tx * (1.0 - ty) * m[i + 1, j]
            + (1.0 - tx) * ty * m[i, j + 1]
            + tx * ty * m[i + 1, j + 1]
        )


# Replaces SigmoidSelfVeto in pyForwardFolding/factor.py (keep its entry in FACTORSTR_CLASS_MAPPING).
# The names of the per-event variables are now set per instance in the config, like
# ModelInterpolator's baseline_weight / alternative_weight, so the factor can be used once per
# flux component. Without them it reads "eps0" and "s" as before.


class SigmoidSelfVeto(AbstractUnbinnedFactor):
    """
    Self-veto passing fraction, parametrized per event as a sigmoid in `eps`.

    Parameters required by this factor are: `eps`.
    Variables required by this factor are the sigmoid's per-event midpoint and width, whose
    names are set per instance (e.g. "eps0_conv" and "s_conv").

    Args:
        name (str): Identifier for the factor.
        eps0 (str): Name of the per-event midpoint variable. Defaults to "eps0".
        s (str): Name of the per-event width variable. Defaults to "s".
        param_mapping (dict): Dictionary mapping factor parameter names to names in the parameter dictionary.
    """

    def __init__(
        self,
        name: str,
        eps0: str = "eps0",
        s: str = "s",
        param_mapping: dict[str, str] | None = None,
    ):
        super().__init__(name, param_mapping)
        self.eps0_key = eps0
        self.s_key = s
        self.factor_parameters = ["eps"]
        self.req_vars = [self.eps0_key, self.s_key]

    @classmethod
    def construct_from(cls, config: dict[str, Any]) -> "SigmoidSelfVeto":
        return SigmoidSelfVeto(
            name=config["name"],
            eps0=config.get("eps0", "eps0"),
            s=config.get("s", "s"),
            param_mapping=config.get("param_mapping", None),
        )

    def evaluate(
        self,
        input_variables: dict[str, Array | float],
        parameter_values: dict[str, float],
    ) -> Array:
        input_values = get_required_variable_values(self, input_variables)
        eps = get_parameter_values(self, parameter_values)["eps"]
        z = (eps - input_values[self.eps0_key]) / input_values[self.s_key]
        return backend.sigmoid(-z)  # 1 / (1 + exp(z)), numerically stable

# Power law with an exponential cutoff, for pyForwardFolding/factor.py.
#
# Paste the class into pyForwardFolding/factor.py (after PowerLawFlux; it uses the same imports:
# Any, Dict, List, Optional, Union, Array, backend, AbstractUnbinnedFactor,
# get_required_variable_values, get_parameter_values) and register it in FACTORSTR_CLASS_MAPPING:
#
#     "PowerLawCutoffFlux": PowerLawCutoffFlux,
#
# Config example (cutoff exponent free, as parameter src_beta):
#
#   - name: src_spectrum
#     type: PowerLawCutoffFlux
#     pivot_energy: 1.0E+5
#     baseline_norm: 0.5E-18
#     param_mapping:
#       flux_norm: src_norm
#       spectral_index: src_index
#       logEcut: src_logEcut
#       cutoff_exponent: src_beta   # or a number to fix it, e.g. 1.0 (the default) or 0.5

class PowerLawCutoffFlux(AbstractUnbinnedFactor):
    """
    Factor that applies a power law flux model with an exponential cutoff:

        flux = baseline_norm * flux_norm * (E / pivot_energy)^(-spectral_index)
               * exp(-(E / E_cut)^cutoff_exponent),        E_cut = 10**logEcut

    E_cut is where the flux has dropped to 1/e of the power law, whatever the exponent; the
    exponent sets how sharply it turns over there (1: exponential; < 1: softer, as for a
    population of sources with a spread of cutoffs, or for neutrinos from pp interactions,
    about 0.5; > 1: sharper).

    By default flux_norm normalizes the power law before the cutoff: it is the flux at
    pivot_energy only when E_cut is well above pivot_energy (at E_cut = pivot_energy the flux
    there is flux_norm/e). For logEcut -> infinity the factor becomes PowerLawFlux.

    With normalize_at_pivot, the cutoff is normalized at the pivot instead:

        flux = baseline_norm * flux_norm * (E / pivot_energy)^(-spectral_index)
               * exp(-[(E / E_cut)^cutoff_exponent - (pivot_energy / E_cut)^cutoff_exponent])

    so baseline_norm * flux_norm is exactly the flux at pivot_energy, for every index and
    cutoff. With the pivot near the energies the data constrain (the decorrelation energy),
    flux_norm then stays of order one at low cutoffs instead of growing like
    exp((E / E_cut)^cutoff_exponent). The spectra are the same; only flux_norm means
    something else:
        flux_norm(normalize_at_pivot) = flux_norm(default) * exp(-(pivot_energy / E_cut)^cutoff_exponent)

    Parameters required by this factor are: `flux_norm`, `spectral_index`, `logEcut` and
    `cutoff_exponent`. `cutoff_exponent` is fixed at 1 unless param_mapping maps it to a
    parameter name (free) or to another number (fixed).
    Variables required by this factor are: `true_energy`.

    Args:
        name (str): Identifier for the factor.
        pivot_energy (float): Reference energy for the power law.
        baseline_norm (float): Baseline normalization factor.
        param_mapping (dict): Dictionary mapping factor parameter names to names in the parameter
            dictionary (str) or to fixed values (number).
        normalize_at_pivot (bool): Normalize the cutoff at pivot_energy, so that flux_norm is the
            flux there (see above). Default False.
    """

    def __init__(
        self,
        name: str,
        pivot_energy: float,
        baseline_norm: float,
        param_mapping: dict[str, str | float] | None = None,
        normalize_at_pivot: bool = False,
    ):
        param_mapping = dict(param_mapping or {})
        param_mapping.setdefault("cutoff_exponent", 1.0)  # exponential unless mapped
        super().__init__(name, param_mapping)
        self.pivot_energy = pivot_energy
        self.baseline_norm = baseline_norm
        self.normalize_at_pivot = bool(normalize_at_pivot)
        self.factor_parameters: list[str] = ["flux_norm", "spectral_index", "logEcut", "cutoff_exponent"]
        self.req_vars: list[str] = ["true_energy"]

    @classmethod
    def construct_from(cls, config: dict[str, Any]) -> "PowerLawCutoffFlux":
        param_mapping = dict(config.get("param_mapping") or {})
        if "cutoff_exponent" in config:  # also accept a fixed value as a config key
            param_mapping.setdefault("cutoff_exponent", float(config["cutoff_exponent"]))
        return PowerLawCutoffFlux(
            name=config["name"],
            pivot_energy=config["pivot_energy"],
            baseline_norm=config["baseline_norm"],
            param_mapping=param_mapping,
            normalize_at_pivot=config.get("normalize_at_pivot", False),
        )

    def evaluate(
        self,
        input_variables: dict[str, Array | float],
        parameter_values: dict[str, float],
    ) -> Array:
        input_values = get_required_variable_values(self, input_variables)
        exposed_values = get_parameter_values(self, parameter_values)
        true_energy = input_values["true_energy"]
        flux_norm = exposed_values["flux_norm"]
        spectral_index = exposed_values["spectral_index"]
        e_cut = backend.power(10.0, exposed_values["logEcut"])
        beta = exposed_values["cutoff_exponent"]
        exponent = -backend.power(true_energy / e_cut, beta)
        if self.normalize_at_pivot:  # one exp of the difference: no huge or tiny intermediates
            exponent = exponent + backend.power(self.pivot_energy / e_cut, beta)
        return (
            flux_norm
            * self.baseline_norm
            * backend.power(true_energy / self.pivot_energy, -spectral_index)
            * backend.exp(exponent)
        )
        
class PerEventComponent(AbstractBinnedFactor):
    """
    A per-event component (baseline weight times its factors), binned per event on every axis of
    the histogram, the extended one included, and added to the histogram like a template.
 
    Config, in a histogram's hist_factors:
        - type: PerEventComponent
          name: unresolved_tracks              # unique per histogram (key of its bin-index cache)
          baseline_weight: baseline_weight     # per-event weight the factors multiply
          extend_variable: right_acension_NF   # variable of the histogram's extended axis
          factors: [...]                       # unbinned factor configs, as in the factors section
 
    Parameters are those of the wrapped factors, each with its own param_mapping.
    """
 
    def __init__(
        self,
        name: str,
        binning: AbstractBinning,
        factors: list[AbstractUnbinnedFactor],
        baseline_weight: str = "baseline_weight",
        extend_variable: str | None = None,
    ):
        super().__init__(name, binning, None)
        from .binning import RectangularBinning
 
        self.factors = list(factors)
        self.baseline_weight = baseline_weight
        edges_extend = getattr(binning, "bin_edges_n1d", None)
        if edges_extend is not None:  # RectangularBinningExtended: bin the extended axis too
            if extend_variable is None:
                raise ValueError(
                    f"{name}: the histogram has an extended axis; set extend_variable to its variable"
                )
            variables = (*binning.bin_variables, extend_variable)
            edges = (*binning.bin_edges, edges_extend)
        else:
            variables, edges = tuple(binning.bin_variables), tuple(binning.bin_edges)
        self.event_binning = RectangularBinning(tuple(variables), tuple(edges))
        if tuple(self.event_binning.hist_dims) != tuple(binning.hist_dims):
            raise ValueError(
                f"{name}: per-event binning {self.event_binning.hist_dims} does not match the "
                f"histogram's {binning.hist_dims}"
            )
 
    @classmethod
    def construct_from(
        cls, config: dict[str, Any], binning: AbstractBinning
    ) -> "PerEventComponent":
        import copy  # the factor configs may be YAML aliases shared with the factors section
 
        return PerEventComponent(
            name=config["name"],
            binning=binning,
            factors=[AbstractUnbinnedFactor.construct_from(copy.deepcopy(f)) for f in config["factors"]],
            baseline_weight=config.get("baseline_weight", "baseline_weight"),
            extend_variable=config.get("extend_variable"),
        )
 
    @property
    def parameter_mapping(self) -> dict[str, str]:
        return {
            f"{factor.name}.{internal}": exposed
            for factor in self.factors
            for internal, exposed in factor.parameter_mapping.items()
        }
 
    @property
    def exposed_parameters(self) -> list[str]:
        return list(dict.fromkeys(p for f in self.factors for p in f.exposed_parameters))
 
    @property
    def required_variables(self) -> list[str]:
        variables = [self.baseline_weight, *self.event_binning.bin_variables]
        for factor in self.factors:
            variables += list(factor.required_variables)
        return list(dict.fromkeys(variables))
 
    def evaluate(
        self,
        input_variables: dict[str, Array | float],
        parameter_values: dict[str, float],
    ) -> tuple[Array, Array | None]:
        weights = backend.asarray(input_variables[self.baseline_weight])
        for factor in self.factors:  # as ModelComponent: baseline weight times every factor
            weights = weights * factor.evaluate(input_variables, parameter_values)
        variables = tuple(
            backend.asarray(input_variables[v]) for v in self.event_binning.bin_variables
        )
        hist = self.event_binning.build_histogram(self.name, weights, variables)
        hist_ssq = self.event_binning.build_histogram(self.name, weights * weights, variables)
        return hist, hist_ssq

FACTORSTR_CLASS_MAPPING = {
    "PowerLawFlux": PowerLawFlux,
    "BrokenPowerLawFlux": BrokenPowerLawFlux,
    "SignalMixture": SignalMixture,
    "SignalMixtureKappa": SignalMixture,
    "GaisserZenithFactor": GaisserZenithFactor,
    "FlavorRatio": FlavorRatio,
    "FluxNorm": FluxNorm,
    "SegmentedPlane": SegmentedPlane,
    "GalacticPlaneBox": GalacticPlaneBox,
    "SnowstormGauss": SnowstormGauss,
    "DeltaGamma": DeltaGamma,
    "GradientReweight": GradientReweight,
    "ClassifierGradientReweight": ClassifierGradientReweight,
    "ModelInterpolator": ModelInterpolator,
    "VetoThreshold": VetoThreshold,
    "FixedVeto": FixedVeto,
    "SoftCut": SoftCut,
    "SnowStormGradient": SnowStormGradient,
    "ScaledTemplate": ScaledTemplate,
    "BinnedSignalMixture": BinnedSignalMixture,
    "PerBinPolynomial": PerBinPolynomial,
    "FlowStormSurrogate": FlowStormSurrogate,
    "ProjectedGalacticDisk": ProjectedGalacticDisk,
    "SigmoidSelfVeto": SigmoidSelfVeto,
    "PowerLawCutoffFlux": PowerLawCutoffFlux,
    "PerEventComponent": PerEventComponent,
}

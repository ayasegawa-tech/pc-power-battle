"""
================================================================================
                    HARMONIA UNIVERSALIS: THE SACRED GEOMETRY
================================================================================
A Pure Mathematical Binary Geometric Pattern Generator
Created for the High-Precision Geometric Aesthetics Grand Prix.

Mathematical Principles & Compositional Hierarchy:
    1. Outer Framework & Spandrel Frieze:
       - Triple-nested precision quadrilateral border
       - Continuous Greek Key / Meander fretwork & crenellated micro-dentils
       - Quad-corner quarter rosettes with radial cusps & spandrel tessellation
    2. Zone 0 (Outer Ring, r in [0.865, 0.942]):
       - 96-crenel dentil ring
       - 48-fold / 96-fold harmonic Guilloché lace (trochoidal interference)
       - 48 pearl roundels marking nodal intersections
    3. Zone 1 (Gothic Tracery, r in [0.700, 0.860]):
       - 32 great Gothic cusped pointed lancet arches
       - Pointed trefoils (three-circle tangent motifs) at arch vertices
       - Radiating Gothic fan ribs and alternating positive-negative shading
    4. Zone 2 (Islamic Khatam Girih, r in [0.470, 0.686]):
       - 16-pointed star rosette (Khatam-e-Sulaiman) interlacing strapwork
       - Double-ribbon strapwork weaves with geometric diamond-facet hatching
    5. Zone 3 (Sacred Rosette, r in [0.270, 0.456]):
       - 24-fold interlocking Flower of Life circles and Apollonian arcs
       - Harmonic radial veins and concentric pearl separators
    6. Zone 4 (Nested Metatron Stars, r in [0.080, 0.258]):
       - Multi-tier nested 16-pointed and 8-pointed star polygons
       - Micro-diamond checkerboard facets in star tips
    7. Zone 5 (Celestial Core, r in [0.000, 0.075]):
       - 16-arm logarithmic golden spiral (Spidron spiral, b = ln(phi)/(pi/2))
       - Concentric micro-jewel rings and central singularity bead

Strict Binary Constraint:
    Every pixel is mathematically mapped to strictly (0, 0, 0) or (255, 255, 255).
================================================================================
"""

import argparse
import time
from typing import Tuple
import cv2
import numpy as np


class MathematicalHarmonics:
    """Foundational mathematical and group-theoretic transformations."""

    @staticmethod
    def fold_dihedral(theta: np.ndarray, n: int) -> np.ndarray:
        r"""
        Fold polar angle theta under the dihedral reflection group D_n.

        Maps theta \in (-\pi, \pi] into the fundamental sector [0, \pi / n].
        Every ray in the fundamental sector reflects across boundary rays,
        guaranteeing perfect 2n-fold bilateral reflection symmetry.
        """
        sector = 2.0 * np.pi / n
        return np.abs(np.mod(theta, sector) - sector / 2.0)

    @staticmethod
    def signed_distance_pointed_arch(
        x: np.ndarray, y: np.ndarray, cx: float, cy: float, radius: float
    ) -> np.ndarray:
        """
        Compute the signed distance field to a Gothic pointed lancet arch.

        Constructed as the intersection of two offset circular arcs:
            d_arch(x, y) = max( ||(x, y) - (cx, -cy)|| - R,  ||(x, y) - (cx, cy)|| - R )
        """
        d_left = np.sqrt((x - cx) ** 2 + (y + cy) ** 2) - radius
        d_right = np.sqrt((x - cx) ** 2 + (y - cy) ** 2) - radius
        return np.maximum(d_left, d_right)


class FrameAndSpandrelRenderer:
    """Renders the outer square framework, Greek meander, and corner spandrels."""

    @staticmethod
    def render(
        canvas: np.ndarray,
        x: np.ndarray,
        y: np.ndarray,
        r: np.ndarray,
        theta: np.ndarray,
        x_abs: np.ndarray,
        y_abs: np.ndarray,
        p_edge: np.ndarray,
        p_tang: np.ndarray,
    ) -> None:
        # Triple-nested outer square framing lines
        canvas |= np.abs(p_edge - 0.988) < 0.0025
        canvas |= np.abs(p_edge - 0.976) < 0.0020
        canvas |= np.abs(p_edge - 0.958) < 0.0020
        canvas |= np.abs(p_edge - 0.946) < 0.0025

        # Greek Key / Meander Fretwork [0.958, 0.976]
        fret_phase = np.mod(p_tang * 72.0, 1.0)
        fret_d = np.abs(p_edge - 0.967)
        meander = (
            (p_edge >= 0.958)
            & (p_edge <= 0.976)
            & (
                ((fret_d < 0.0022) & (fret_phase > 0.22))
                | ((np.abs(fret_phase - 0.22) < 0.07) & (p_edge > 0.967))
                | ((np.abs(fret_phase - 0.78) < 0.07) & (p_edge < 0.967))
            )
        )
        canvas |= meander

        # Outer dentil frieze in [0.976, 0.988]
        dentils = (
            (p_edge >= 0.976)
            & (p_edge <= 0.988)
            & (np.abs(np.mod(p_tang * 144.0, 1.0) - 0.5) < 0.25)
        )
        canvas |= dentils

        # Spandrels: region outside main disc (r > 0.942) and inside square (p_edge <= 0.946)
        in_spandrel = (r > 0.942) & (p_edge <= 0.946)

        # 1. Concentric radial ripple rings extending outward into spandrel
        for rad in np.arange(0.955, 1.35, 0.022):
            canvas |= (np.abs(r - rad) < 0.0022) & in_spandrel

        # 2. 96-fold radial rays traversing the spandrel
        th96 = MathematicalHarmonics.fold_dihedral(theta, 96)
        canvas |= (th96 < (np.pi / 96 * 0.15)) & in_spandrel

        # 3. Corner rosettes & cusped arcs anchored at the 4 square corners
        cx = 0.946 - x_abs
        cy = 0.946 - y_abs
        cr = np.sqrt(cx**2 + cy**2)
        cth = np.arctan2(cy, cx)

        for c_rad in np.arange(0.06, 0.46, 0.045):
            canvas |= (np.abs(cr - c_rad) < 0.0022) & in_spandrel

        c_cusps = (
            (np.abs(np.sin(cth * 16)) < 0.07) & (cr <= 0.45) & (cr >= 0.06)
        )
        c_diag = (np.abs(x_abs - y_abs) < 0.0022) & (cr <= 0.52)
        c_spiro = (
            np.abs(cr - (0.215 + 0.035 * np.sin(16 * cth))) < 0.0025
        ) | (np.abs(cr - (0.290 + 0.030 * np.cos(24 * cth))) < 0.0025)

        canvas |= (c_cusps | c_diag | c_spiro) & in_spandrel


class OuterRimRenderer:
    """Zone 0: Perimeter dentils, Guilloché trochoid waves, and pearl roundels."""

    @staticmethod
    def render(
        canvas: np.ndarray, r: np.ndarray, theta: np.ndarray
    ) -> None:
        # Framing concentric boundary circles
        canvas |= np.abs(r - 0.942) < 0.0030
        canvas |= np.abs(r - 0.930) < 0.0020
        canvas |= np.abs(r - 0.872) < 0.0030
        canvas |= np.abs(r - 0.860) < 0.0020

        # 96-crenel dentil ring in [0.930, 0.942]
        th96 = MathematicalHarmonics.fold_dihedral(theta, 96)
        dentils = (r >= 0.930) & (r <= 0.942) & (th96 < (np.pi / 96 * 0.50))
        canvas |= dentils

        # 48-fold Guilloché lace in [0.872, 0.930]
        # Multi-harmonic trochoid curves: r(\theta) = R_0 + \sum A_k \sin(k \theta + \phi_k)
        gw1 = 0.901 + 0.022 * np.sin(48 * theta)
        gw2 = 0.901 + 0.022 * np.sin(48 * theta + np.pi)
        gw3 = 0.901 + 0.016 * np.cos(96 * theta)
        gw4 = 0.901 + 0.026 * np.sin(24 * theta)

        in_band = (r < 0.930) & (r > 0.872)
        canvas |= (np.abs(r - gw1) < 0.0025) & in_band
        canvas |= (np.abs(r - gw2) < 0.0025) & in_band
        canvas |= (np.abs(r - gw3) < 0.0020) & in_band
        canvas |= (np.abs(r - gw4) < 0.0020) & in_band

        # 48 Pearl roundels with concentric cores at nodal crossings
        th48 = MathematicalHarmonics.fold_dihedral(theta, 48)
        px = r * np.cos(th48) - 0.901
        py = r * np.sin(th48)
        pd = np.sqrt(px**2 + py**2)
        pearls = (np.abs(pd - 0.007) < 0.0020) | (pd < 0.0030)
        canvas |= pearls


class GothicRoseRenderer:
    """Zone 1: 32 Gothic pointed lancet arches, trefoils, and ribbed tracery."""

    @staticmethod
    def render(
        canvas: np.ndarray, r: np.ndarray, theta: np.ndarray
    ) -> None:
        th32 = MathematicalHarmonics.fold_dihedral(theta, 32)
        x32 = r * np.cos(th32)
        y32 = r * np.sin(th32)

        # Lancet arch signed distance field
        arch_dist = MathematicalHarmonics.signed_distance_pointed_arch(
            x32, y32, cx=0.70, cy=0.052, radius=0.165
        )

        # Concentric arch moldings
        in_zone = (r <= 0.860) & (r >= 0.700)
        canvas |= (np.abs(arch_dist) < 0.0035) & in_zone
        canvas |= (np.abs(arch_dist + 0.010) < 0.0025) & in_zone
        canvas |= (np.abs(arch_dist + 0.020) < 0.0020) & in_zone
        canvas |= (np.abs(arch_dist + 0.030) < 0.0020) & in_zone

        # Trefoils (three-circle tangent motif) in upper arch cusp
        tf_cx1, tf_cy1 = 0.812, 0.0
        tf_cx2, tf_cy2 = 0.772, 0.019
        tf_cx3, tf_cy3 = 0.772, -0.019
        tf_rad = 0.017
        tf1 = np.abs(np.sqrt((x32 - tf_cx1) ** 2 + (y32 - tf_cy1) ** 2) - tf_rad) < 0.0025
        tf2 = np.abs(np.sqrt((x32 - tf_cx2) ** 2 + (y32 - tf_cy2) ** 2) - tf_rad) < 0.0025
        tf3 = np.abs(np.sqrt((x32 - tf_cx3) ** 2 + (y32 - tf_cy3) ** 2) - tf_rad) < 0.0025
        canvas |= (tf1 | tf2 | tf3) & in_zone

        # Gothic fan tracery ribs inside arches
        sector_idx_32 = np.floor(
            np.mod(theta + np.pi / 32, 2 * np.pi) / (2 * np.pi / 32)
        ).astype(int)
        is_even_32 = sector_idx_32 % 2 == 0

        arch_interior = (arch_dist < -0.030) & (r >= 0.715) & (r <= 0.830)
        fan_lines = (
            (np.abs(y32 - x32 * np.tan(np.pi / 64)) < 0.0020)
            | (np.abs(y32 - x32 * np.tan(np.pi / 96)) < 0.0020)
        )
        canvas |= arch_interior & (
            fan_lines | ((np.sin(r * 240.0) > 0.35) & is_even_32)
        )

        # Colonnette dividing rays between arches
        canvas |= (y32 < 0.0025) & in_zone

        # Zone boundary separators
        canvas |= np.abs(r - 0.700) < 0.0035
        canvas |= np.abs(r - 0.686) < 0.0020


class IslamicGirihRenderer:
    """Zone 2: 16-pointed Khatam-e-Sulaiman star rosette and interlacing strapwork."""

    @staticmethod
    def render(
        canvas: np.ndarray, r: np.ndarray, theta: np.ndarray
    ) -> None:
        th16 = MathematicalHarmonics.fold_dihedral(theta, 16)
        x16 = r * np.cos(th16)
        y16 = r * np.sin(th16)

        # Khatam 16-star strapwork lines: x \cos(\phi) + y \sin(\phi) = d
        phi1 = np.pi * 3.0 / 8.0  # 67.5 degrees
        phi2 = np.pi * 1.0 / 8.0  # 22.5 degrees
        phi3 = np.pi * 2.0 / 8.0  # 45.0 degrees

        d1 = x16 * np.cos(phi1) + y16 * np.sin(phi1) - 0.380
        d2 = x16 * np.cos(phi2) + y16 * np.sin(phi2) - 0.575
        d3 = x16 * np.cos(phi3) + y16 * np.sin(phi3) - 0.480

        def strap(d: np.ndarray, w: float = 0.0050) -> np.ndarray:
            return (np.abs(d) < w) & (np.abs(d) > (w - 0.0018))

        in_zone = (r >= 0.470) & (r <= 0.686)
        g_straps = (
            strap(d1)
            | strap(d2)
            | strap(d3)
            | (np.abs(d1) < 0.0010)
            | (np.abs(d2) < 0.0010)
            | (np.abs(d3) < 0.0010)
        ) & in_zone
        canvas |= g_straps

        # 16-pointed Khatam star polygon tip outlines
        star_tips = (
            (np.abs(x16 * np.sin(1.18) - y16 * np.cos(1.18) - 0.275) < 0.0025)
            | (np.abs(x16 * np.sin(0.39) + y16 * np.cos(0.39) - 0.515) < 0.0025)
        ) & in_zone
        canvas |= star_tips

        # Geometric diamond micro-hatching inside Girih facet cells
        facet_hatch = (
            (np.abs(np.mod(d1 * 90.0, 1.0) - 0.5) < 0.22)
            ^ (np.abs(np.mod(d2 * 90.0, 1.0) - 0.5) < 0.22)
        ) & (r >= 0.500) & (r <= 0.660) & (~g_straps)
        canvas |= facet_hatch

        # Zone boundary separators
        canvas |= np.abs(r - 0.470) < 0.0035
        canvas |= np.abs(r - 0.456) < 0.0020


class SacredRosetteRenderer:
    """Zone 3: 24-fold Flower of Life interlocking arcs and harmonic petal veins."""

    @staticmethod
    def render(
        canvas: np.ndarray, r: np.ndarray, theta: np.ndarray
    ) -> None:
        th24 = MathematicalHarmonics.fold_dihedral(theta, 24)
        x24 = r * np.cos(th24)
        y24 = r * np.sin(th24)

        # Primary tier: centers at radius 0.360, radius 0.135
        d_c1 = np.abs(np.sqrt((x24 - 0.360) ** 2 + y24**2) - 0.135)
        # Secondary tier: centers at radius 0.310, radius 0.095
        d_c2 = np.abs(np.sqrt((x24 - 0.310) ** 2 + y24**2) - 0.095)

        in_zone = (r >= 0.270) & (r <= 0.456)
        fol_lines = (
            (d_c1 < 0.0025)
            | (np.abs(d_c1 - 0.010) < 0.0020)
            | (np.abs(d_c1 - 0.020) < 0.0018)
            | (d_c2 < 0.0025)
            | (np.abs(d_c2 - 0.010) < 0.0020)
            | (np.abs(d_c2 - 0.020) < 0.0018)
        ) & in_zone
        canvas |= fol_lines

        # Radial petal veins
        petal_veins = (
            np.abs(y24 - x24 * np.tan(np.pi / 48)) < 0.0018
        ) & in_zone
        canvas |= petal_veins

        # Concentric rosette pearl rings
        canvas |= np.abs(r - 0.410) < 0.0025
        canvas |= np.abs(r - 0.360) < 0.0025
        canvas |= np.abs(r - 0.310) < 0.0025
        canvas |= np.abs(r - 0.270) < 0.0035
        canvas |= np.abs(r - 0.258) < 0.0020


class CelestialCoreRenderer:
    """Zone 4 & 5: Nested Metatron star polygons, Golden Spidron spiral, and jewel."""

    @staticmethod
    def render(
        canvas: np.ndarray, r: np.ndarray, theta: np.ndarray
    ) -> None:
        # ---------------------------------------------------------
        # Zone 4: Multi-tier nested star polygons (r in [0.075, 0.258])
        # ---------------------------------------------------------
        th16 = MathematicalHarmonics.fold_dihedral(theta, 16)
        x16 = r * np.cos(th16)
        y16 = r * np.sin(th16)

        # Tier 1: 16-pointed Star Polygon
        s1_l1 = np.abs(x16 * np.sin(1.15) - y16 * np.cos(1.15) - 0.110)
        s1_l2 = np.abs(x16 * np.sin(0.42) + y16 * np.cos(0.42) - 0.200)

        in_z4_outer = (r >= 0.160) & (r <= 0.258)
        star1_mesh = (
            (s1_l1 < 0.0025)
            | (np.abs(s1_l1 - 0.007) < 0.0018)
            | (np.abs(s1_l1 - 0.014) < 0.0018)
            | (s1_l2 < 0.0025)
            | (np.abs(s1_l2 - 0.007) < 0.0018)
            | (np.abs(s1_l2 - 0.014) < 0.0018)
        ) & in_z4_outer
        canvas |= star1_mesh

        # Tier 2: 8-pointed Star Polygon
        th8 = MathematicalHarmonics.fold_dihedral(theta, 8)
        x8 = r * np.cos(th8)
        y8 = r * np.sin(th8)

        s2_l1 = np.abs(x8 * np.tan(np.pi / 8) + y8 - 0.082)
        s2_l2 = np.abs(x8 * np.tan(np.pi / 8) - y8 - 0.082)
        in_z4_inner = (r >= 0.075) & (r <= 0.170)
        star2_mesh = (
            (s2_l1 < 0.0025)
            | (np.abs(s2_l1 - 0.006) < 0.0018)
            | (s2_l2 < 0.0025)
            | (np.abs(s2_l2 - 0.006) < 0.0018)
        ) & in_z4_inner
        canvas |= star2_mesh

        # Micro-diamond checkerboard facets in star tips
        star_tri = (
            (x16 * np.sin(1.15) - y16 * np.cos(1.15) > 0.110)
            & (r >= 0.180)
            & (r <= 0.255)
        )
        star_checker = (np.sin(r * 300.0) > 0) ^ (np.sin(theta * 32.0) > 0)
        canvas ^= star_tri & star_checker

        # Concentric rings in Zone 4
        canvas |= np.abs(r - 0.210) < 0.0020
        canvas |= np.abs(r - 0.165) < 0.0025
        canvas |= np.abs(r - 0.125) < 0.0020
        canvas |= np.abs(r - 0.085) < 0.0025
        canvas |= np.abs(r - 0.075) < 0.0018

        # ---------------------------------------------------------
        # Zone 5: Central Singularity & Golden Spiral (r < 0.075)
        # ---------------------------------------------------------
        # 16-arm Logarithmic Golden Spiral (Spidron spiral)
        # r(\theta) = r_0 \exp(b \theta),  b = \ln(\phi) / (\pi / 2)
        phi = (1.0 + np.sqrt(5.0)) / 2.0
        b_golden = np.log(phi) / (np.pi / 2.0)  # ~0.3063489
        log_r = np.log(np.maximum(r, 1e-6))
        spiral_phase = np.mod(theta * 16.0 + log_r / b_golden, 2.0 * np.pi)
        spiral_arms = (
            (np.abs(spiral_phase - np.pi) < 0.75)
            & (r <= 0.075)
            & (r >= 0.010)
        )
        canvas |= spiral_arms

        # Concentric micro-jewel rings & brilliant central core
        canvas |= np.abs(r - 0.052) < 0.0018
        canvas |= np.abs(r - 0.034) < 0.0018
        canvas |= np.abs(r - 0.018) < 0.0018
        canvas |= r <= 0.0070  # Central singularity bead


class GeometricMandalaEngine:
    """Master orchestrator for high-precision binary geometric synthesis."""

    def __init__(self, size: int = 4096) -> None:
        self.size = size

    def generate(self) -> Tuple[np.ndarray, dict]:
        """Synthesize the pattern and return the 3-channel binary image and metrics."""
        t0 = time.time()

        # Coordinate grid in normalized Euclidean domain [-1.0, 1.0] x [-1.0, 1.0]
        coords = np.linspace(-1.0, 1.0, self.size, dtype=np.float64)
        x, y = np.meshgrid(coords, coords)

        r = np.sqrt(x**2 + y**2)
        theta = np.arctan2(y, x)

        x_abs = np.abs(x)
        y_abs = np.abs(y)
        p_edge = np.maximum(x_abs, y_abs)
        p_tang = np.where(x_abs > y_abs, y, x)

        # Monolithic binary canvas (False = 0, True = 255)
        canvas = np.zeros((self.size, self.size), dtype=bool)

        # Pipeline execution across hierarchical geometric layers
        FrameAndSpandrelRenderer.render(
            canvas, x, y, r, theta, x_abs, y_abs, p_edge, p_tang
        )
        OuterRimRenderer.render(canvas, r, theta)
        GothicRoseRenderer.render(canvas, r, theta)
        IslamicGirihRenderer.render(canvas, r, theta)
        SacredRosetteRenderer.render(canvas, r, theta)
        CelestialCoreRenderer.render(canvas, r, theta)

        # Convert boolean field into 8-bit unsigned integer (strictly 0 or 255)
        img_gray = np.where(canvas, 255, 0).astype(np.uint8)
        img_rgb = np.stack([img_gray, img_gray, img_gray], axis=-1)

        elapsed = time.time() - t0
        unique_vals = np.unique(img_rgb)
        white_ratio = float(np.mean(canvas))

        metrics = {
            "elapsed_seconds": elapsed,
            "resolution": (self.size, self.size),
            "total_pixels": self.size * self.size,
            "white_pixel_ratio": white_ratio,
            "black_pixel_ratio": 1.0 - white_ratio,
            "unique_values": unique_vals.tolist(),
        }

        # Strict invariant assertion
        assert np.all(
            np.isin(unique_vals, [0, 255])
        ), f"Rule violation: Non-binary pixel values detected: {unique_vals}"

        return img_rgb, metrics


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Harmonia Universalis: High-Precision Pure Binary Geometric Pattern Generator",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument(
        "--size",
        type=int,
        default=4096,
        help="Resolution of output square image in pixels (e.g. 2048, 4096, 8192)",
    )
    parser.add_argument(
        "--output",
        type=str,
        default="geometric_pattern.png",
        help="Target output filepath for the generated binary image",
    )
    args = parser.parse_args()

    print("================================================================================")
    print("           HARMONIA UNIVERSALIS: THE SACRED GEOMETRY OF INFINITY")
    print("================================================================================")
    print(f"Target Resolution : {args.size} x {args.size} pixels ({args.size * args.size:,} pixels)")
    print(f"Output File       : {args.output}")
    print("Synthesizing mathematical geometry layers...")

    engine = GeometricMandalaEngine(size=args.size)
    image, metrics = engine.generate()

    # Save lossless PNG image
    cv2.imwrite(args.output, image)

    print("\n------------------------- Generation & Verification -------------------------")
    print(f"Status            : SUCCESS")
    print(f"Compute Time      : {metrics['elapsed_seconds']:.2f} seconds")
    print(f"Pixel Values      : {metrics['unique_values']} (Strict Rule: strictly 0 or 255)")
    print(f"White Pixel Ratio : {metrics['white_pixel_ratio'] * 100:.2f}%")
    print(f"Black Pixel Ratio : {metrics['black_pixel_ratio'] * 100:.2f}%")
    print(f"File Saved At     : {args.output}")
    print("================================================================================")


if __name__ == "__main__":
    main()

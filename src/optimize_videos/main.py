#!/usr/bin/env python3

"""
Script para optimizar videos en Termux usando ffmpeg.
Reduce significativamente el tamaño de videos manteniendo buena calidad.
"""

import argparse
import subprocess
import sys
from pathlib import Path
from typing import List, Tuple


# Colores para terminal
class Colors:
    RED = "\033[0;31m"
    GREEN = "\033[0;32m"
    YELLOW = "\033[1;33m"
    BLUE = "\033[0;34m"
    CYAN = "\033[0;36m"
    NC = "\033[0m"  # No Color


class VideoOptimizer:
    """Optimizador de videos usando ffmpeg"""

    # Extensiones de video soportadas
    VIDEO_EXTENSIONS = {
        ".mp4",
        ".mkv",
        ".avi",
        ".mov",
        ".flv",
        ".wmv",
        ".webm",
        ".3gp",
        ".m4v",
        ".MOV",
        ".MP4",
    }

    def __init__(
        self,
        videos_dir: str = ".",
        output_dir: str = "optimized_videos",
        bitrate: str = "2M",
        audio_bitrate: str = "128k",
        codec: str = "libx264",
        preset: str = "medium",
        resolution: str | None = None,
        verbose: bool = False,
    ):
        """
        Inicializa el optimizador.

        Args:
            videos_dir: Directorio con videos
            output_dir: Directorio de salida
            bitrate: Bitrate de video (ej: 1M, 2M)
            audio_bitrate: Bitrate de audio (ej: 128k)
            codec: Codec a usar (libx264, hevc)
            preset: Velocidad de codificación
            resolution: Resolución opcional (ej: 1280:720)
            verbose: Mostrar salida de ffmpeg
        """
        self.videos_dir = Path(videos_dir)
        self.output_dir = Path(output_dir)
        self.bitrate = bitrate
        self.audio_bitrate = audio_bitrate
        self.codec = codec
        self.preset = preset
        self.resolution = resolution
        self.verbose = verbose
        self.processed = 0
        self.skipped = 0
        self.failed = 0

    def check_ffmpeg(self) -> bool:
        """Verifica que ffmpeg esté instalado"""
        try:
            subprocess.run(["ffmpeg", "-version"], capture_output=True, timeout=5)
            return True
        except (FileNotFoundError, subprocess.TimeoutExpired):
            return False

    def validate_inputs(self) -> bool:
        """Valida las entradas y configuración"""
        if not self.videos_dir.exists():
            print(
                f"{Colors.RED}Error: El directorio '{self.videos_dir}' no existe{Colors.NC}"
            )
            return False

        if not self.check_ffmpeg():
            print(f"{Colors.RED}Error: ffmpeg no está instalado{Colors.NC}")
            print(f"{Colors.YELLOW}Instálalo con: pkg install ffmpeg{Colors.NC}")
            return False

        return True

    def create_output_dir(self) -> bool:
        """Crea el directorio de salida"""
        try:
            self.output_dir.mkdir(parents=True, exist_ok=True)
            print(
                f"{Colors.GREEN}Directorio de salida: {self.output_dir.absolute()}{Colors.NC}\n"
            )
            return True
        except Exception as e:
            print(f"{Colors.RED}Error al crear directorio de salida: {e}{Colors.NC}")
            return False

    def find_videos(self) -> List[Path]:
        """Encuentra todos los videos en el directorio"""
        videos = []
        for ext in self.VIDEO_EXTENSIONS:
            videos.extend(self.videos_dir.glob(f"*{ext}"))
        return sorted(videos)

    def get_file_size(self, path: Path) -> Tuple[float, str]:
        """Obtiene el tamaño del archivo en bytes y formato legible"""
        size_bytes = float(path.stat().st_size)

        for unit in ["B", "KB", "MB", "GB"]:
            if size_bytes < 1024:
                return size_bytes, f"{size_bytes:.1f}{unit}"
            size_bytes /= 1024

        return size_bytes, f"{size_bytes:.1f}TB"

    def get_video_info(self, video_path: Path) -> dict:
        """Obtiene información del video usando ffprobe"""
        try:
            cmd = [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration:stream=width,height,codec_type",
                "-of",
                "default=noprint_wrappers=1:nokey=1:noinfer_type=0",
                str(video_path),
            ]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)

            # Parsear salida básica
            return {"available": True}
        except BaseException:
            return {"available": False}

    def build_ffmpeg_command(self, input_file: Path, output_file: Path) -> List[str]:
        """Construye el comando de ffmpeg"""
        cmd = ["ffmpeg", "-i", str(input_file)]

        # Codec y bitrate de video
        cmd.extend(["-c:v", self.codec])
        cmd.extend(["-b:v", self.bitrate])
        cmd.extend(["-preset", self.preset])

        # Audio
        cmd.extend(["-c:a", "aac"])
        cmd.extend(["-b:a", self.audio_bitrate])

        # Resolución opcional
        if self.resolution:
            filter_str = f"scale={self.resolution}:force_original_aspect_ratio=decrease:force_divisible_by=2"
            cmd.extend(["-vf", filter_str])

        # Opciones adicionales
        cmd.extend(["-y", str(output_file)])  # Sobrescribir sin preguntar

        return cmd

    def run_ffmpeg(self, cmd: List[str]) -> bool:
        """Ejecuta ffmpeg"""
        try:
            if self.verbose:
                # Mostrar toda la salida
                subprocess.run(cmd, check=True, timeout=3600)
            else:
                # Solo mostrar errors y progreso
                subprocess.run(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    check=True,
                    timeout=3600,
                )
            return True
        except subprocess.CalledProcessError as e:
            print(f"{Colors.RED}Error en ffmpeg:{Colors.NC}")
            if e.stderr:
                print(e.stderr.decode("utf-8", errors="ignore")[-500:])
            return False
        except subprocess.TimeoutExpired:
            print(f"{Colors.RED}Timeout: El video tardó demasiado{Colors.NC}")
            return False
        except Exception as e:
            print(f"{Colors.RED}Error: {e}{Colors.NC}")
            return False

    def calculate_reduction(self, original_bytes: float, output_bytes: float) -> str:
        """Calcula el porcentaje de reducción"""
        if original_bytes <= 0:
            return "0%"
        reduction = (original_bytes - output_bytes) * 100 // original_bytes
        return f"{reduction}%"

    def print_config(self):
        """Imprime la configuración actual"""
        print(f"{Colors.BLUE}=== Configuración ==={Colors.NC}")
        print(f"Directorio de entrada: {self.videos_dir.absolute()}")
        print(f"Directorio de salida: {self.output_dir.absolute()}")
        print(f"Codec: {self.codec}")
        print(f"Bitrate video: {self.bitrate}")
        print(f"Bitrate audio: {self.audio_bitrate}")
        print(f"Preset: {self.preset}")
        if self.resolution:
            print(f"Resolución: {self.resolution}")
        print()

    def process_videos(self):
        """Procesa todos los videos encontrados"""
        videos = self.find_videos()

        if not videos:
            print(
                f"{Colors.RED}No se encontraron videos en: {self.videos_dir}{Colors.NC}"
            )
            return False

        print(f"{Colors.YELLOW}Buscando videos...{Colors.NC}")
        print(f"{Colors.GREEN}Se encontraron {len(videos)} video(s){Colors.NC}\n")

        self.print_config()

        original_total_bytes = 0
        output_total_bytes = 0

        for idx, video_path in enumerate(videos, 1):
            filename = video_path.name
            filename_no_ext = video_path.stem
            output_file = self.output_dir / f"{filename_no_ext}_optimized.mp4"

            # Evitar procesar archivos ya optimizados
            if "_optimized" in filename:
                print(
                    f"{Colors.YELLOW}[SALTAR {idx}/{len(videos)}]{Colors.NC} {filename} (ya optimizado)"
                )
                self.skipped += 1
                continue

            # Obtener tamaño de entrada
            original_bytes, input_size = self.get_file_size(video_path)
            original_total_bytes += original_bytes

            print(
                f"{Colors.BLUE}[PROCESANDO {idx}/{len(videos)}]{Colors.NC} {filename} ({input_size})"
            )
            print(f"  {Colors.CYAN}Salida:{Colors.NC} {output_file.name}")

            # Construir y ejecutar comando
            cmd = self.build_ffmpeg_command(video_path, output_file)

            if self.run_ffmpeg(cmd):
                if output_file.exists():
                    output_bytes, output_size = self.get_file_size(output_file)
                    output_total_bytes += output_bytes
                    reduction = self.calculate_reduction(original_bytes, output_bytes)

                    print(
                        f"{Colors.GREEN}[OK]{Colors.NC} {input_size} → {output_size} ({Colors.GREEN}reducción: {reduction}{Colors.NC})"
                    )
                    self.processed += 1
                else:
                    print(
                        f"{Colors.RED}[ERROR]{Colors.NC} El archivo de salida no se creó"
                    )
                    self.failed += 1
            else:
                print(f"{Colors.RED}[ERROR]{Colors.NC} Fallo al procesar {filename}")
                self.failed += 1

            print()

        # Resumen final
        self.print_summary(original_total_bytes, output_total_bytes)
        return self.processed > 0

    def print_summary(self, original_bytes: float, output_bytes: float):
        """Imprime el resumen final"""
        print(f"{Colors.BLUE}=== Resumen ==={Colors.NC}")
        print(
            f"Total de videos encontrados: {self.processed + self.skipped + self.failed}"
        )
        print(f"{Colors.GREEN}Procesados correctamente: {self.processed}{Colors.NC}")
        print(f"{Colors.YELLOW}Saltados: {self.skipped}{Colors.NC}")
        print(f"{Colors.RED}Errores: {self.failed}{Colors.NC}")
        print()

        if self.processed > 0 and original_bytes > 0:
            saved_bytes = original_bytes - output_bytes
            if saved_bytes > 0:
                # Convertir a MB o GB
                if saved_bytes < 1024 * 1024:
                    saved = saved_bytes / 1024
                    unit = "KB"
                elif saved_bytes < 1024 * 1024 * 1024:
                    saved = saved_bytes / (1024 * 1024)
                    unit = "MB"
                else:
                    saved = saved_bytes / (1024 * 1024 * 1024)
                    unit = "GB"

                print(f"{Colors.GREEN}Espacio ahorrado: ~{saved:.1f} {unit}{Colors.NC}")

                # Calcular porcentaje global
                reduction_pct = (saved_bytes * 100) // original_bytes
                print(f"{Colors.GREEN}Reducción global: ~{reduction_pct}%{Colors.NC}")

        print()
        print(f"{Colors.GREEN}¡Proceso completado!{Colors.NC}")
        print(
            f"Los videos optimizados se encuentran en: {Colors.CYAN}{self.output_dir.absolute()}{Colors.NC}"
        )


def main():
    """Función principal"""
    parser = argparse.ArgumentParser(
        description="Optimizar videos usando ffmpeg en Termux",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ejemplos:
  # Optimizar videos del directorio actual
  python3 optimize_videos.py

  # Máxima compresión (H.265)
  python3 optimize_videos.py -c hevc -b 1M -p slow

  # Reducir a 720p
  python3 optimize_videos.py -r 1280:720 -b 1.5M

  # Procesar directorio específico
  python3 optimize_videos.py -d /sdcard/DCIM/Camera -b 1M

  # Compresión rápida
  python3 optimize_videos.py -b 2M -p faster
        """,
    )

    parser.add_argument(
        "-d",
        "--dir",
        default=".",
        help="Directorio con videos (default: directorio actual)",
    )

    parser.add_argument(
        "-o",
        "--output",
        default="optimized_videos",
        help="Directorio de salida (default: optimized_videos)",
    )

    parser.add_argument(
        "-b",
        "--bitrate",
        default="2M",
        help="Bitrate de video (default: 2M). Ejemplos: 1M, 2M, 3M",
    )

    parser.add_argument(
        "-a",
        "--audio",
        default="128k",
        help="Bitrate de audio (default: 128k). Ejemplos: 64k, 128k",
    )

    parser.add_argument(
        "-c",
        "--codec",
        default="libx264",
        choices=["libx264", "hevc"],
        help="Codec de video (default: libx264)",
    )

    parser.add_argument(
        "-p",
        "--preset",
        default="medium",
        choices=[
            "ultrafast",
            "superfast",
            "veryfast",
            "faster",
            "fast",
            "medium",
            "slow",
            "slower",
            "veryslow",
        ],
        help="Velocidad de codificación (default: medium)",
    )

    parser.add_argument(
        "-r", "--resolution", help="Resolución (ej: 1280:720, 1920:1080)"
    )

    parser.add_argument(
        "-v", "--verbose", action="store_true", help="Mostrar salida completa de ffmpeg"
    )

    args = parser.parse_args()

    # Crear optimizador
    optimizer = VideoOptimizer(
        videos_dir=args.dir,
        output_dir=args.output,
        bitrate=args.bitrate,
        audio_bitrate=args.audio,
        codec=args.codec,
        preset=args.preset,
        resolution=args.resolution,
        verbose=args.verbose,
    )

    # Validar inputs
    if not optimizer.validate_inputs():
        sys.exit(1)

    # Crear directorio de salida
    if not optimizer.create_output_dir():
        sys.exit(1)

    # Procesar videos
    success = optimizer.process_videos()

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n{Colors.YELLOW}Proceso cancelado por el usuario{Colors.NC}")
        sys.exit(1)
    except Exception as e:
        print(f"{Colors.RED}Error inesperado: {e}{Colors.NC}")
        sys.exit(1)

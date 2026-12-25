#include <opencv2/opencv.hpp>
#include <complex>

int main()
{
    constexpr int size = 4800;
    constexpr int max_iter = 400;
    constexpr std::complex<double> center(0.09788, -0.61953);
    constexpr double span = 0.0001;
    constexpr double real_min = center.real() - span / 2.0;
    constexpr double imag_min = center.imag() - span / 2.0;

    cv::Mat image(size, size, CV_8UC1);

    for (int y = 0; y < size; y++)
    {
        const double imag = imag_min + span * static_cast<double>(size - 1 - y) / size;
        for (int x = 0; x < size; x++)
        {
            const double real = real_min + span * static_cast<double>(x) / size;
            std::complex<double> c(real, imag);
            std::complex<double> z(0.0, 0.0);
            bool escaped = false;
            for (int iter = 0; iter < max_iter; iter++)
            {
                z = z * z + c;
                if (std::norm(z) > 4.0)
                {
                    escaped = true;
                    break;
                }
            }
            image.at<uchar>(y, x) = escaped ? 0 : 255;
        }
    }

    cv::imwrite("output.png", image);
}

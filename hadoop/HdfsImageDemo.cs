using System;
using System.Collections.Specialized;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Net;
using System.Text;

namespace HdfsImageDownloader
{
    /// <summary>
    /// 配置常量类
    /// </summary>
    public static class Config
    {
        // 图片名称配置文件路径
        public const string ConfigFilePath = @"D:\python-language-app\hdfsDemo\image_names.txt";
        // 图片下载保存目录
        public const string DownloadDir = "downloaded_images";
        // HDFS 请求基础URL
        public const string HdfsBaseUrl = "http://10.10.10.test:14000/webhdfs/v1/mnt/photo/";
        // HDFS 请求参数
        public const string HdfsOpParam = "OPEN";
        public const string HdfsUserNameParam = "hadoop";
    }

    /// <summary>
    /// 日志工具类（同时输出到控制台和文件）
    /// </summary>
    public static class Logger
    {
        private static readonly object _lockObj = new object();
        private const string LogFilePath = "getimg.log";

        /// <summary>
        /// 格式化日志内容
        /// </summary>
        private static string FormatLog(string level, string message, Exception ex = null)
        {
            var time = DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss");
            var logContent = $"{time} - {level} - {message}";
            // 异常详情（可选）
            if (ex != null)
            {
                logContent += $"\r\n异常堆栈：{ex.ToString()}";
            }
            return logContent;
        }

        public static void Info(string message) => WriteLog(FormatLog("INFO", message));
        public static void Warning(string message) => WriteLog(FormatLog("WARNING", message));
        public static void Error(string message) => WriteLog(FormatLog("ERROR", message));
        public static void Critical(string message, Exception ex = null) => WriteLog(FormatLog("CRITICAL", message, ex));

        /// <summary>
        /// 写入日志（线程安全）
        /// </summary>
        private static void WriteLog(string logContent)
        {
            lock (_lockObj)
            {
                // 输出到控制台
                Console.WriteLine(logContent);

                // 写入日志文件（UTF8编码）
                try
                {
                    File.AppendAllText(LogFilePath, logContent + Environment.NewLine, Encoding.UTF8);
                }
                catch (Exception ex)
                {
                    Console.WriteLine($"日志写入失败：{ex.Message}");
                }
            }
        }
    }

    class Program
    {
        /// <summary>
        /// 创建下载目录（不存在则创建）
        /// </summary>
        private static void CreateDownloadDir()
        {
            try
            {
                if (!Directory.Exists(Config.DownloadDir))
                {
                    Directory.CreateDirectory(Config.DownloadDir);
                    Logger.Info($"创建下载文件夹成功：{Config.DownloadDir}");
                }
                else
                {
                    Logger.Info($"下载文件夹已存在：{Config.DownloadDir}");
                }
            }
            catch (Exception ex)
            {
                Logger.Error($"创建下载文件夹失败：{ex.Message}");
                throw; // 目录创建失败，终止程序
            }
        }

        /// <summary>
        /// 读取配置文件中的图片名称（每行一个，跳过空行）
        /// </summary>
        private static System.Collections.Generic.List<string> ReadImageNames()
        {
            var imageNames = new System.Collections.Generic.List<string>();
            try
            {
                // 检查配置文件是否存在
                if (!File.Exists(Config.ConfigFilePath))
                {
                    Logger.Error($"配置文件不存在：{Config.ConfigFilePath}");
                    throw new FileNotFoundException("配置文件不存在", Config.ConfigFilePath);
                }

                // 按行读取文件（UTF8编码）
                var lines = File.ReadAllLines(Config.ConfigFilePath, Encoding.UTF8);
                for (int lineNum = 0; lineNum < lines.Length; lineNum++)
                {
                    var imgName = lines[lineNum].Trim();
                    if (string.IsNullOrWhiteSpace(imgName))
                    {
                        Logger.Info($"配置文件第{lineNum + 1}行为空行，跳过");
                        continue;
                    }
                    imageNames.Add(imgName);
                    Logger.Info($"读取配置文件第{lineNum + 1}行：{imgName}");
                }

                if (imageNames.Count == 0)
                {
                    Logger.Warning("配置文件中未读取到任何有效图片名称");
                }
                return imageNames;
            }
            catch (FileNotFoundException ex)
            {
                Logger.Error($"配置文件不存在：{ex.Message}");
                throw;
            }
            catch (UnauthorizedAccessException ex)
            {
                Logger.Error($"无权限读取配置文件：{ex.Message}");
                throw;
            }
            catch (Exception ex)
            {
                Logger.Error($"读取配置文件失败：{ex.Message}");
                throw;
            }
        }

        /// <summary>
        /// 下载单个图片
        /// </summary>
        /// <param name="imgName">图片名称</param>
        /// <returns>下载是否成功</returns>
        private static bool DownloadImage(string imgName)
        {
            // 拼接请求URL和保存路径
            var baseUrl = $"{Config.HdfsBaseUrl}{imgName}";
            var savePath = Path.Combine(Config.DownloadDir, imgName);

            try
            {
                Logger.Info($"开始下载图片：{imgName}，基础URL：{baseUrl}");

                // 构建请求参数（op=OPEN&user.name=hadoop）
                var queryParams = new NameValueCollection
                {
                    {"op", Config.HdfsOpParam},
                    {"user.name", Config.HdfsUserNameParam}
                };
                // 拼接带参数的完整URL（编码避免特殊字符问题）
                var queryString = string.Join("&", queryParams.AllKeys
                    .Select(key => $"{Uri.EscapeDataString(key)}={Uri.EscapeDataString(queryParams[key])}"));
                var requestUrl = $"{baseUrl}?{queryString}";

                // 创建HTTP请求（.NET 4.0 推荐使用HttpWebRequest）
                var request = (HttpWebRequest)WebRequest.Create(requestUrl);
                request.Method = "GET";
                request.Timeout = 30 * 1000; // 30秒超时
                request.UserAgent = "Mozilla/5.0 (Windows NT 6.1; WOW64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/80.0.3987.163 Safari/537.36";

                // 获取响应
                using (var response = (HttpWebResponse)request.GetResponse())
                {
                    // 检查响应状态码
                    if (response.StatusCode != HttpStatusCode.OK)
                    {
                        Logger.Error($"下载图片{imgName}失败：响应状态码{(int)response.StatusCode}，描述：{response.StatusDescription}");
                        return false;
                    }

                    // 读取响应流（复制到内存流避免Image占用原流）
                    using (var responseStream = response.GetResponseStream())
                    {
                        if (responseStream == null)
                        {
                            Logger.Error($"图片{imgName}响应流为空");
                            return false;
                        }

                        using (var ms = new MemoryStream())
                        {
                            responseStream.CopyTo(ms);
                            ms.Position = 0;

                            // 验证是否为有效图片并保存
                            try
                            {
                                using (var img = Image.FromStream(ms))
                                {
                                    ms.Position = 0; // 重置流位置
                                    using (var fs = new FileStream(savePath, FileMode.Create, FileAccess.Write))
                                    {
                                        ms.CopyTo(fs);
                                    }
                                }
                                Logger.Info($"图片{imgName}下载并保存成功，保存路径：{savePath}");
                                return true;
                            }
                            catch (Exception ex)
                            {
                                Logger.Error($"图片{imgName}内容验证/保存失败：{ex.Message}");
                                return false;
                            }
                        }
                    }
                }
            }
            catch (WebException ex)
            {
                // 网络/连接异常处理
                Logger.Error($"图片{imgName}请求失败（网络/连接问题）：{ex.Message}");
                if (ex.Response != null)
                {
                    using (var errResp = (HttpWebResponse)ex.Response)
                    {
                        Logger.Error($"错误响应状态码：{(int)errResp.StatusCode}，描述：{errResp.StatusDescription}");
                    }
                }
                return false;
            }
            catch (Exception ex)
            {
                Logger.Error($"图片{imgName}下载过程中发生未知错误：{ex.Message}");
                return false;
            }
        }

        /// <summary>
        /// 主执行方法
        /// </summary>
        static void Main(string[] args)
        {
            try
            {
                // 1. 创建下载目录
                CreateDownloadDir();

                // 2. 读取图片名称列表
                var imageNames = ReadImageNames();
                if (imageNames.Count == 0)
                {
                    return;
                }

                // 3. 批量下载图片
                int successCount = 0;
                int failCount = 0;
                foreach (var imgName in imageNames)
                {
                    if (DownloadImage(imgName))
                    {
                        successCount++;
                    }
                    else
                    {
                        failCount++;
                    }
                }

                // 4. 输出下载统计
                Logger.Info($"批量下载完成！总计：{imageNames.Count}张，成功：{successCount}张，失败：{failCount}张");
            }
            catch (Exception ex)
            {
                Logger.Critical($"程序执行失败：{ex.Message}", ex);
                throw;
            }

            // 暂停控制台，方便查看结果（按任意键退出）
            Console.WriteLine("\n按任意键退出...");
            Console.ReadKey();
        }
    }
}
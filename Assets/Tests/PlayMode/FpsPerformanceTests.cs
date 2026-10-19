using System;
using System.Collections;
using NUnit.Framework;
using Unity.Netcode;
using Unity.PerformanceTesting;
using Unity.Profiling;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace BrassSouls.Tests.PlayMode
{
    /// <summary>
    /// Testes de desempenho das cenas do jogo: frame time, memória e renderização.
    /// Rodar em Window > General > Test Runner, aba PlayMode.
    /// Resultados em Window > Analysis > Performance Test Report.
    /// FPS = 1000 / frame time (ms).
    /// </summary>
    public class FpsPerformanceTests
    {
        const string MenuScene = "Scene_Main_Menu_01";
        const string WorldScene = "Scene_World_01";

        // Frames descartados antes de medir, para a cena estabilizar.
        const int MenuWarmupFrames = 60;
        const int MenuMeasuredFrames = 300;
        const int WorldWarmupFrames = 120;
        const int WorldMeasuredFrames = 600;

        const double BytesPerMegabyte = 1024d * 1024d;

        [UnityTearDown]
        public IEnumerator TearDown()
        {
            var network = NetworkManager.Singleton;
            if (network != null && network.IsListening)
            {
                network.Shutdown();
                yield return null;
            }
        }

        [UnityTest, Performance, Timeout(300000)]
        public IEnumerator MainMenu_FrameTime()
        {
            yield return LoadScene(MenuScene);
            yield return new WaitForSecondsRealtime(1f);

            yield return MeasureFramesAndCounters(MenuWarmupFrames, MenuMeasuredFrames);
        }

        [UnityTest, Performance, Timeout(300000)]
        public IEnumerator World01_Host_FrameTime()
        {
            yield return LoadScene(MenuScene);
            yield return new WaitForSecondsRealtime(1f);

            var network = NetworkManager.Singleton;
            Assert.IsNotNull(network, "NetworkManager não encontrado na cena do menu.");

            if (!network.IsListening)
            {
                Assert.IsTrue(network.StartHost(),
                    "Falha ao iniciar o host. Verifique se a porta está livre e se não há outra instância do jogo aberta.");
            }

            yield return WaitUntilOrFail(
                () => network.IsListening && network.LocalClient != null && network.LocalClient.PlayerObject != null,
                10f,
                "O jogador local não foi criado após iniciar o host.");

            yield return LoadScene(WorldScene);
            yield return new WaitForSecondsRealtime(3f);

            yield return MeasureFramesAndCounters(WorldWarmupFrames, WorldMeasuredFrames);
        }

        /// <summary>
        /// Mede o frame time e, ao final, registra memória e contadores de renderização
        /// como amostras extras no mesmo relatório.
        /// </summary>
        static IEnumerator MeasureFramesAndCounters(int warmupFrames, int measuredFrames)
        {
            using (var totalUsedMemory = ProfilerRecorder.StartNew(ProfilerCategory.Memory, "Total Used Memory"))
            using (var gcUsedMemory = ProfilerRecorder.StartNew(ProfilerCategory.Memory, "GC Used Memory"))
            using (var gfxUsedMemory = ProfilerRecorder.StartNew(ProfilerCategory.Memory, "Gfx Used Memory"))
            using (var drawCalls = ProfilerRecorder.StartNew(ProfilerCategory.Render, "Draw Calls Count"))
            using (var batches = ProfilerRecorder.StartNew(ProfilerCategory.Render, "Batches Count"))
            using (var triangles = ProfilerRecorder.StartNew(ProfilerCategory.Render, "Triangles Count"))
            {
                yield return Measure.Frames()
                    .WarmupCount(warmupFrames)
                    .MeasurementCount(measuredFrames)
                    .Run();

                ReportMemory("Memória usada (total)", totalUsedMemory);
                ReportMemory("Memória usada (heap C#)", gcUsedMemory);
                ReportMemory("Memória de vídeo usada", gfxUsedMemory);
                ReportCount("Draw calls", drawCalls);
                ReportCount("Batches", batches);
                ReportCount("Triângulos", triangles);
            }
        }

        static void ReportMemory(string name, ProfilerRecorder recorder)
        {
            if (!recorder.Valid || recorder.Count == 0) return;

            var group = new SampleGroup(name, SampleUnit.Megabyte, false);
            Measure.Custom(group, recorder.LastValue / BytesPerMegabyte);
        }

        static void ReportCount(string name, ProfilerRecorder recorder)
        {
            // Contadores de renderização só existem no Editor e em build de desenvolvimento.
            if (!recorder.Valid || recorder.Count == 0) return;

            var group = new SampleGroup(name, SampleUnit.Undefined, false);
            Measure.Custom(group, recorder.LastValue);
        }

        static IEnumerator LoadScene(string sceneName)
        {
            var operation = SceneManager.LoadSceneAsync(sceneName, LoadSceneMode.Single);
            Assert.IsNotNull(operation, $"Cena '{sceneName}' não encontrada. Confira as Build Settings.");

            while (!operation.isDone)
            {
                yield return null;
            }

            yield return null;
        }

        static IEnumerator WaitUntilOrFail(Func<bool> condition, float timeoutSeconds, string failureMessage)
        {
            float elapsed = 0f;
            while (!condition())
            {
                if (elapsed >= timeoutSeconds)
                {
                    Assert.Fail(failureMessage);
                }

                elapsed += Time.unscaledDeltaTime;
                yield return null;
            }
        }
    }
}
